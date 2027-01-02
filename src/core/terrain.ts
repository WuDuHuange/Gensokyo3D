import * as THREE from 'three';

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * Global world offset for Human Village (shifted +120m X, +200m Z from v0.2
 * so Hakurei Shrine and Human Village sit ~440m apart behind winding hills & forest).
 */
export const VILLAGE_OFFSET_X = 120.0;
export const VILLAGE_OFFSET_Z = 200.0;
export const MISTY_LAKE_CENTER_X = 330.0;
export const MISTY_LAKE_CENTER_Z = 540.0;
export const SDM_CENTER_X = 438.0;
export const SDM_CENTER_Z = 535.0;

/**
 * Winding S-curve centerline X(z) for the 290m East Forest Mountain Road
 * connecting Hakurei Foot Plaza (0, 78) to Human Village East Bridge & Gate (120, 368).
 */
export function getEastRoadCenterX(z: number): number {
  if (z <= 78.0) return 0.0;
  if (z >= 366.0) return VILLAGE_OFFSET_X;
  const t = (z - 78.0) / (366.0 - 78.0);
  // Smooth S-curve + natural hillside bend to break direct line-of-sight
  const base = VILLAGE_OFFSET_X * (t * t * (3 - 2 * t));
  const bend = Math.sin(t * Math.PI * 2.0) * -28.0 * Math.sin(t * Math.PI);
  return base + bend;
}

/**
 * Analytical profile for the 60m mountain approach staircase (z = 21.5 -> 77.5).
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
 * Deterministic multi-zone continuous height field for Gensokyo (Shrine -> Curved Forest Road -> Canal -> Human Village).
 */
export function getShrineHeight(x: number, z: number): number {
  // 1. Base rolling Gensokyo mountain-to-basin topography
  const hills =
    Math.sin(x * 0.038) * Math.cos(z * 0.036) * 4.2 +
    Math.sin(x * 0.095 + 1.3) * Math.sin(z * 0.088 - 0.6) * 1.45;

  const backRidge = smoothstep(-8.0, -78.0, z) * 20.0;
  const frontSlope = -smoothstep(20.0, 74.0, z) * 13.5;
  const midBasinDrop = -smoothstep(95.0, 320.0, z) * 4.5;
  // Natural sightline-blocking hillock between Shrine and Village around (45, 195)
  const midHillDist = Math.hypot((x - 42.0) * 0.85, z - 195.0);
  const midHill = (1.0 - smoothstep(18.0, 75.0, midHillDist)) * 13.5;

  let h = hills + backRidge + frontSlope + midBasinDrop + midHill;

  // 2. Flatten main Shrine Precinct plateau at y = 0
  const dxP = Math.max(0, Math.abs(x) - 13.2);
  const dzP = Math.max(0, Math.abs(z - 6.0) - 15.8);
  const plateauWeight = 1.0 - smoothstep(0.0, 9.5, Math.hypot(dxP, dzP));
  h = THREE.MathUtils.lerp(h, 0.0, plateauWeight);

  // 3. Carve smooth 60m staircase corridor & foot plaza
  if (z > 20.0 && z < 92.0) {
    const stairHalfW = z > 72.0 ? 9.0 : 3.6;
    const dxS = Math.max(0, Math.abs(x) - stairHalfW);
    const dzS = z > 84.0 ? z - 84.0 : 0.0;
    const stairWeight = (1.0 - smoothstep(0.0, 7.5, Math.hypot(dxS, dzS))) * smoothstep(20.0, 22.5, z);
    const targetStairY = getApproachStairProfileY(z) - 0.06;
    h = THREE.MathUtils.lerp(h, targetStairY, stairWeight);
  }

  // 4. Carve West Shrine Pond basin at (-19.5, 2.5) + Yan §8.1 bank ring
  const pondDist = Math.hypot(x + 19.5, z - 2.5);
  const pondWeight = 1.0 - smoothstep(3.2, 8.8, pondDist);
  if (pondWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, -1.45, pondWeight);
  }
  const bankWeight = smoothstep(4.6, 6.2, pondDist) * (1.0 - smoothstep(8.0, 11.5, pondDist));
  if (bankWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, -0.12, bankWeight);
  }

  // 5. Northeast Sakura Overlook terrace at (16.5, -15.5), y = +4.2
  const overlookDist = Math.hypot(x - 16.5, z + 15.5);
  const overlookWeight = 1.0 - smoothstep(4.2, 10.5, overlookDist);
  if (overlookWeight > 0.001) {
    h = THREE.MathUtils.lerp(h, 4.2, overlookWeight);
  }

  // 6. Winding 290m East Forest Road (z = 80 -> 366) curving around hills to Human Village
  if (z > 78.0 && z < 370.0) {
    const roadX = getEastRoadCenterX(z);
    const distFromRoad = Math.abs(x - roadX);
    const roadT = smoothstep(82.0, 355.0, z);
    const roadTargetY = THREE.MathUtils.lerp(-13.56, -18.0, roadT);
    const roadMask = (1.0 - smoothstep(4.5, 15.0, distFromRoad)) * smoothstep(78.0, 84.0, z);
    if (roadMask > 0.001) {
      h = THREE.MathUtils.lerp(h, roadTargetY, roadMask);
    }
  }

  // 7. Human Village Basin Plateau centered at (120, 410), flattened cleanly at y = -18.0
  if (z > 335.0) {
    const vx = x - VILLAGE_OFFSET_X;
    const vz = z - (210.0 + VILLAGE_OFFSET_Z);
    const dxV = Math.max(0, Math.abs(vx) - 56.0);
    const dzV = Math.max(0, Math.abs(vz) - 48.0);
    const villageWeight = 1.0 - smoothstep(0.0, 18.0, Math.hypot(dxV, dzV));
    if (villageWeight > 0.001) {
      h = THREE.MathUtils.lerp(h, -18.0, villageWeight);
    }
  }

  // 8. Human Village Moat Canal running east-west at z = 359 (just outside East Gate at z=368)
  const canalZ = 359.0 + Math.sin((x - VILLAGE_OFFSET_X) * 0.025) * 3.5;
  const canalDist = Math.abs(z - canalZ);
  if (canalDist < 8.5 && x > VILLAGE_OFFSET_X - 85 && x < VILLAGE_OFFSET_X + 85) {
    const canalWeight = 1.0 - smoothstep(3.2, 7.2, canalDist);
    if (canalWeight > 0.001) {
      h = THREE.MathUtils.lerp(h, -20.2, canalWeight);
    }
  }

  // 9. Misty Lake Basin (large elliptical lake SE of Human Village, water surface at y = -19.2)
  const lakeNorm = Math.hypot((x - MISTY_LAKE_CENTER_X) / 84.0, (z - MISTY_LAKE_CENTER_Z) / 68.0);
  if (lakeNorm < 1.35) {
    // Bank lip around r in [0.95, 1.35] so lake water never floats on low ground
    const lakeBankW = smoothstep(0.88, 1.05, lakeNorm) * (1.0 - smoothstep(1.12, 1.35, lakeNorm));
    if (lakeBankW > 0.001) {
      h = THREE.MathUtils.lerp(h, -17.8, lakeBankW);
    }
    const lakeBasinW = 1.0 - smoothstep(0.65, 1.02, lakeNorm);
    if (lakeBasinW > 0.001) {
      h = THREE.MathUtils.lerp(h, -23.2, lakeBasinW);
    }
  }

  // 10. Scarlet Devil Mansion East-Shore Terrace at (438, 535), flattened at y = -15.5
  if (x > 385.0 && z > 480.0 && z < 595.0) {
    const dxSDM = Math.max(0, Math.abs(x - SDM_CENTER_X) - 34.0);
    const dzSDM = Math.max(0, Math.abs(z - SDM_CENTER_Z) - 30.0);
    const sdmWeight = 1.0 - smoothstep(0.0, 14.0, Math.hypot(dxSDM, dzSDM));
    if (sdmWeight > 0.001) {
      h = THREE.MathUtils.lerp(h, -15.5, sdmWeight);
    }
  }

  return h;
}

export function createShrineTerrain(gradientMap?: THREE.DataTexture): {
  mesh: THREE.Mesh<THREE.BufferGeometry, THREE.Material>;
  setStyle: (style: 'anime' | 'pbr') => void;
} {
  const widthX = 760;
  const depthZ = 820;
  const segX = 180;
  const segZ = 196;
  const indexedGeo = new THREE.PlaneGeometry(widthX, depthZ, segX, segZ);
  indexedGeo.rotateX(-Math.PI / 2);
  // Center terrain at (200, 0, 290) -> X in [-180, 580], Z in [-120, 700]
  indexedGeo.translate(200, 0, 290);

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

    const pondDist = Math.hypot(avgX + 19.5, avgZ - 2.5);
    const canalZ = 359.0 + Math.sin((avgX - VILLAGE_OFFSET_X) * 0.025) * 3.5;
    const inCanal = Math.abs(avgZ - canalZ) < 5.0 && avgX > VILLAGE_OFFSET_X - 80 && avgX < VILLAGE_OFFSET_X + 80;

    const beastPathZ = 6.0 + Math.sin((avgX - 14.0) * 0.14) * 5.0 + (avgX - 14.0) * 0.45;
    const onBeastPath = avgX > 12.5 && avgX < 48.0 && Math.abs(avgZ - beastPathZ) < 1.8;
    const onFootPlaza = avgZ > 73.0 && avgZ < 85.0 && Math.abs(avgX) < 8.5;

    const roadX = getEastRoadCenterX(avgZ);
    const eastRoadEdgeBlend =
      avgZ >= 84.0 && avgZ < 366.0 ? 1.0 - smoothstep(3.2, 6.4, Math.abs(avgX - roadX)) : 0.0;

    const vx = avgX - VILLAGE_OFFSET_X;
    const vz = avgZ - VILLAGE_OFFSET_Z;
    const onVillageMainStreet = vz >= 166.0 && vz <= 246.0 && Math.abs(vx) < 6.4;
    const onVillagePlaza = Math.hypot(vx, vz - 224.0) < 16.5;

    const lakeNorm = Math.hypot((avgX - MISTY_LAKE_CENTER_X) / 84.0, (avgZ - MISTY_LAKE_CENTER_Z) / 68.0);
    const onSdmCourtyard =
      Math.abs(avgX - SDM_CENTER_X) < 32.0 && Math.abs(avgZ - SDM_CENTER_Z) < 26.0;

    if ((pondDist < 6.4 && avgY < -0.25) || (inCanal && avgY < -18.4) || (lakeNorm < 1.0 && avgY < -19.0)) {
      tmp.copy(cPondBed);
    } else if (ny < 0.78) {
      tmp.copy(cRockCliff);
    } else if (onVillageMainStreet || onVillagePlaza || onSdmCourtyard) {
      tmp.copy(cVillageStone);
    } else if (eastRoadEdgeBlend > 0.01) {
      tmp.copy(cGrass).lerp(cDirtPath, eastRoadEdgeBlend);
    } else if (onBeastPath || onFootPlaza) {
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
