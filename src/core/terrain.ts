import * as THREE from 'three';

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * Analytical profile for the 60m mountain approach staircase (z = 21.5 -> 77.5).
 * Shared by both the visual stair blocks and future character WalkSurface queries.
 * - Flight 1: z 22.0 -> 38.5 (drop 0.0 -> -4.5)
 * - Upper Landing: z 38.5 -> 42.5 (y = -4.5)
 * - Flight 2: z 42.5 -> 58.5 (drop -4.5 -> -9.0)
 * - Lower Landing: z 58.5 -> 62.5 (y = -9.0)
 * - Flight 3: z 62.5 -> 74.5 (drop -9.0 -> -13.5)
 * - Foot Plaza: z >= 74.5 (y = -13.5)
 */
export function getApproachStairProfileY(z: number): number {
  if (z <= 22.0) return 0.0;
  if (z < 38.5) return -4.5 * ((z - 22.0) / 16.5);
  if (z <= 42.5) return -4.5;
  if (z < 58.5) return -4.5 - 4.5 * ((z - 42.5) / 16.0);
  if (z <= 62.5) return -9.0;
  if (z < 74.5) return -9.0 - 4.5 * ((z - 62.5) / 12.0);
  return -13.5;
}

/**
 * Deterministic multi-zone continuous height field for Hakurei Shrine & surroundings (240m x 240m).
 */
export function getShrineHeight(x: number, z: number): number {
  // 1. Base natural mountain hillside slope: high in back (-Z), sloping down in front (+Z)
  const hills =
    Math.sin(x * 0.052) * Math.cos(z * 0.048) * 3.4 +
    Math.sin(x * 0.11 + 1.3) * Math.sin(z * 0.10 - 0.6) * 1.25;

  const backRidge = smoothstep(-8.0, -72.0, z) * 18.0;
  const frontSlope = -smoothstep(20.0, 74.0, z) * 13.5;
  let h = hills + backRidge + frontSlope;

  // 2. Flatten main Shrine Precinct plateau at y = 0 (covers Hall, Torii, 8 props, Storehouse)
  const dxP = Math.max(0, Math.abs(x) - 13.2);
  const dzP = Math.max(0, Math.abs(z - 6.0) - 15.8);
  const plateauWeight = 1.0 - smoothstep(0.0, 9.5, Math.hypot(dxP, dzP));
  h = THREE.MathUtils.lerp(h, 0.0, plateauWeight);

  // 3. Carve smooth 60m staircase corridor & foot plaza matching getApproachStairProfileY(z)
  if (z > 20.0 && z < 96.0) {
    const stairHalfW = z > 72.0 ? 9.0 : 3.6;
    const dxS = Math.max(0, Math.abs(x) - stairHalfW);
    const dzS = z > 84.0 ? z - 84.0 : 0.0;
    const stairWeight = (1.0 - smoothstep(0.0, 7.5, Math.hypot(dxS, dzS))) * smoothstep(20.0, 22.5, z);
    const targetStairY = getApproachStairProfileY(z) - 0.06;
    h = THREE.MathUtils.lerp(h, targetStairY, stairWeight);
  }

  // 4. Carve West Shrine Pond basin at (-19.5, 2.5), bottom y = -1.45, water surface at y = -0.35
  const pondDist = Math.hypot(x + 19.5, z - 2.5);
  const pondWeight = 1.0 - smoothstep(3.2, 8.8, pondDist);
  if (pondWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, -1.45, pondWeight);
  }
  // 4b. Pond bank ring (per Yan §8.1): raise lip above water (-0.35) so NW rim never floats
  const bankWeight = smoothstep(4.6, 6.2, pondDist) * (1.0 - smoothstep(8.0, 11.5, pondDist));
  if (bankWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, -0.12, bankWeight);
  }

  // 5. Raise Northeast Sakura Overlook terrace at (16.5, -15.5), y = +4.2
  const overlookDist = Math.hypot(x - 16.5, z + 15.5);
  const overlookWeight = 1.0 - smoothstep(4.2, 10.5, overlookDist);
  if (overlookWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, 4.2, overlookWeight);
  }

  // 6. East Forest Road (z = 82 -> 165) gently descending from Foot Plaza (-13.56) to Human Village (-18.0)
  if (z > 80.0 && z < 168.0) {
    const roadT = smoothstep(82.0, 165.0, z);
    const roadTargetY = THREE.MathUtils.lerp(-13.56, -18.0, roadT);
    const roadMask = (1.0 - smoothstep(4.2, 13.5, Math.abs(x))) * smoothstep(80.0, 84.0, z);
    if (roadMask > 0.001) {
      h = THREE.MathUtils.lerp(h, roadTargetY, roadMask);
    }
  }

  // 7. Human Village Basin Plateau (x in [-52, 52], z in [165, 255]) flattened cleanly at y = -18.0
  if (z > 150.0) {
    const dxV = Math.max(0, Math.abs(x) - 52.0);
    const dzV = Math.max(0, Math.abs(z - 210.0) - 45.0);
    const villageWeight = 1.0 - smoothstep(0.0, 14.0, Math.hypot(dxV, dzV));
    if (villageWeight > 0.001) {
      h = THREE.MathUtils.lerp(h, -18.0, villageWeight);
    }
  }

  return h;
}

export function createShrineTerrain(gradientMap?: THREE.DataTexture): {
  mesh: THREE.Mesh<THREE.BufferGeometry, THREE.Material>;
  setStyle: (style: 'anime' | 'pbr') => void;
} {
  const widthX = 360;
  const depthZ = 420;
  const segX = 128;
  const segZ = 152;
  const indexedGeo = new THREE.PlaneGeometry(widthX, depthZ, segX, segZ);
  indexedGeo.rotateX(-Math.PI / 2);
  // Shift plane center to z = +95 so it spans z in [-115, +305], covering Shrine + East Road + Human Village
  indexedGeo.translate(0, 0, 95);

  const pos = indexedGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    pos.setY(i, getShrineHeight(x, z));
  }

  const geo = indexedGeo.toNonIndexed();
  indexedGeo.dispose();
  geo.computeVertexNormals();

  const p = geo.attributes.position;
  const norm = geo.attributes.normal;
  const colors = new Float32Array(p.count * 3);

  const cGrass = new THREE.Color(0x547c47);
  const cMoss = new THREE.Color(0x3f6439);
  const cDirtPath = new THREE.Color(0x9b8662);
  const cVillageStone = new THREE.Color(0xa6a39b);
  const cRockCliff = new THREE.Color(0x63676e);
  const cPondBed = new THREE.Color(0x2d4b4a);
  const cMountain = new THREE.Color(0x476840);
  const tmp = new THREE.Color();

  for (let i = 0; i < p.count; i += 3) {
    const avgX = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3;
    const avgY = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3;
    const avgZ = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;
    const ny = (norm.getY(i) + norm.getY(i + 1) + norm.getY(i + 2)) / 3;

    // Semantic terrain coloring without textures
    const pondDist = Math.hypot(avgX + 19.5, avgZ - 2.5);
    const beastPathZ = 6.0 + Math.sin((avgX - 14.0) * 0.14) * 5.0 + (avgX - 14.0) * 0.45;
    const onBeastPath = avgX > 12.5 && avgX < 48.0 && Math.abs(avgZ - beastPathZ) < 1.8;
    const onFootPlaza = avgZ > 73.0 && avgZ < 85.0 && Math.abs(avgX) < 8.5;
    const onEastRoad = avgZ >= 84.0 && avgZ < 168.0 && Math.abs(avgX) < 4.5;
    const eastRoadEdgeBlend =
      avgZ >= 84.0 && avgZ < 168.0 ? 1.0 - smoothstep(3.2, 6.2, Math.abs(avgX)) : 0.0;
    const onVillageMainStreet = avgZ >= 166.0 && avgZ <= 246.0 && Math.abs(avgX) < 6.2;
    const onVillagePlaza = Math.hypot(avgX, avgZ - 224.0) < 16.5;

    if (pondDist < 6.4 && avgY < -0.25) {
      tmp.copy(cPondBed);
    } else if (ny < 0.78) {
      tmp.copy(cRockCliff);
    } else if (onVillageMainStreet || onVillagePlaza) {
      tmp.copy(cVillageStone);
    } else if (eastRoadEdgeBlend > 0.01) {
      tmp.copy(cGrass).lerp(cDirtPath, eastRoadEdgeBlend);
    } else if (onBeastPath || onFootPlaza || onEastRoad) {
      tmp.copy(cDirtPath);
    } else if (avgY > 5.0) {
      tmp.copy(cMountain).lerp(cMoss, Math.min(1, (avgY - 5.0) / 10.0));
    } else {
      const n = (Math.sin(avgX * 0.31 + avgZ * 0.27) + 1) * 0.5;
      tmp.copy(cGrass).lerp(cMoss, n * 0.35);
    }

    for (let k = 0; k < 3; k++) {
      colors[(i + k) * 3] = tmp.r;
      colors[(i + k) * 3 + 1] = tmp.g;
      colors[(i + k) * 3 + 2] = tmp.b;
    }
  }

  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));

  const toonMat = new THREE.MeshToonMaterial({
    vertexColors: true,
    gradientMap: gradientMap ?? null,
  });
  const pbrMat = new THREE.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.94,
    metalness: 0.0,
    flatShading: true,
  });

  const mesh = new THREE.Mesh<THREE.BufferGeometry, THREE.Material>(geo, toonMat);
  mesh.receiveShadow = true;

  return {
    mesh,
    setStyle: (style) => {
      mesh.material = style === 'anime' ? toonMat : pbrMat;
    },
  };
}
