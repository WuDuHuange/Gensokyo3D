import * as THREE from 'three';

function smoothstep(edge0: number, edge1: number, x: number): number {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)));
  return t * t * (3 - 2 * t);
}

/**
 * Deterministic continuous height field for the Hakurei Shrine highland.
 * Uses a smooth rounded-box flatten mask so the shrine precinct sits flush at y=0.
 */
export function getShrineHeight(x: number, z: number): number {
  // Precinct flat plateau centered around (0, 6.5) covering Hall + Torii + Approach
  const dx = Math.max(0, Math.abs(x) - 12.5);
  const dz = Math.max(0, Math.abs(z - 6.5) - 15.5);
  const distFromPlateau = Math.hypot(dx, dz);
  const mask = smoothstep(0.0, 14.0, distFromPlateau);

  if (mask <= 0.0001) return 0.0;

  // Rolling eastern hillside behind the shrine (-Z) and gentle slope down toward the village (+Z)
  const hills =
    Math.sin(x * 0.065) * Math.cos(z * 0.055) * 3.8 +
    Math.sin(x * 0.14 + 1.1) * Math.sin(z * 0.12 - 0.7) * 1.3;

  const backMountain = smoothstep(-6.0, -45.0, z) * 11.5;
  const frontValleyDrop = -smoothstep(24.0, 58.0, z) * 6.5;

  return (hills + backMountain + frontValleyDrop) * mask;
}

export function createShrineTerrain(gradientMap?: THREE.DataTexture): {
  mesh: THREE.Mesh;
  setStyle: (style: 'anime' | 'pbr') => void;
} {
  const size = 150;
  const segments = 64;
  const indexedGeo = new THREE.PlaneGeometry(size, size, segments, segments);
  indexedGeo.rotateX(-Math.PI / 2);

  const pos = indexedGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    pos.setY(i, getShrineHeight(x, z));
  }

  // Convert to non-indexed for crisp stylized flat-shaded vertex-colored facets
  const geo = indexedGeo.toNonIndexed();
  indexedGeo.dispose();
  geo.computeVertexNormals();

  const p = geo.attributes.position;
  const colors = new Float32Array(p.count * 3);
  const cGrass = new THREE.Color(0x537a46);
  const cMoss = new THREE.Color(0x3f6338);
  const cHill = new THREE.Color(0x64804c);
  const cValley = new THREE.Color(0x41643f);
  const tmp = new THREE.Color();

  for (let i = 0; i < p.count; i += 3) {
    const avgY = (p.getY(i) + p.getY(i + 1) + p.getY(i + 2)) / 3;
    const avgX = (p.getX(i) + p.getX(i + 1) + p.getX(i + 2)) / 3;
    const avgZ = (p.getZ(i) + p.getZ(i + 1) + p.getZ(i + 2)) / 3;

    if (avgY < -0.5) {
      tmp.copy(cValley);
    } else if (avgY > 3.5) {
      tmp.copy(cHill).lerp(cMoss, Math.min(1, (avgY - 3.5) / 8.0));
    } else {
      const n = (Math.sin(avgX * 0.37 + avgZ * 0.29) + 1) * 0.5;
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
