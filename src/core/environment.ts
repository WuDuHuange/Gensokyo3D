import * as THREE from 'three';
import type { MaterialRegistry } from './palette';
import {
  getApproachStairProfileY,
  MISTY_LAKE_CENTER_X,
  MISTY_LAKE_CENTER_Z,
  VILLAGE_OFFSET_X,
} from './terrain';

export interface SurroundingEnvironment {
  group: THREE.Group;
  update: (elapsed: number, nightFactor: number) => void;
}

/**
 * Builds the 60m analytical mountain staircase, dry-stone retaining walls (Ishigaki),
 * animated anime shrine pond surface, and distant Gensokyo mountain ring.
 */
export function createShrineSurroundings(materials: MaterialRegistry): SurroundingEnvironment {
  const group = new THREE.Group();

  // 1. 60m Analytical Mountain Staircase (InstancedMesh: 1 draw call for all steps + landings)
  const stepMat = materials.get('MAT_STONE_LIGHT')!;
  const curbMat = materials.get('MAT_STONE_DARK')!;

  const stepSpecs: { z: number; y: number; depth: number; height: number }[] = [];
  const addFlight = (zStart: number, zEnd: number, steps: number) => {
    const dz = (zEnd - zStart) / steps;
    for (let i = 0; i < steps; i++) {
      const zMid = zStart + (i + 0.5) * dz;
      const yTop = getApproachStairProfileY(zMid);
      stepSpecs.push({ z: zMid, y: yTop, depth: dz + 0.06, height: 0.55 });
    }
  };

  addFlight(22.0, 38.5, 22);
  stepSpecs.push({ z: 40.5, y: -4.5, depth: 4.1, height: 0.65 }); // Upper landing
  addFlight(42.5, 58.5, 22);
  stepSpecs.push({ z: 60.5, y: -9.0, depth: 4.1, height: 0.65 }); // Lower landing
  addFlight(62.5, 74.5, 18);

  const unitBox = new THREE.BoxGeometry(1, 1, 1);
  const stepInst = new THREE.InstancedMesh(unitBox, stepMat, stepSpecs.length);
  stepInst.receiveShadow = true;
  stepInst.castShadow = true;

  const curbInst = new THREE.InstancedMesh(unitBox, curbMat, stepSpecs.length * 2);
  curbInst.receiveShadow = true;
  curbInst.castShadow = true;

  const dummy = new THREE.Object3D();
  stepSpecs.forEach((s, idx) => {
    dummy.position.set(0, s.y - s.height * 0.5, s.z);
    dummy.scale.set(3.8, s.height, s.depth);
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    stepInst.setMatrixAt(idx, dummy.matrix);

    // Flanking stone cheek curbs along both sides of the staircase
    for (let side = 0; side < 2; side++) {
      const sx = side === 0 ? -2.18 : 2.18;
      dummy.position.set(sx, s.y - 0.12, s.z);
      dummy.scale.set(0.56, 0.78, s.depth + 0.04);
      dummy.updateMatrix();
      curbInst.setMatrixAt(idx * 2 + side, dummy.matrix);
    }
  });
  stepInst.instanceMatrix.needsUpdate = true;
  curbInst.instanceMatrix.needsUpdate = true;
  group.add(stepInst, curbInst);

  // 2. Dry-Stone Masonry Retaining Walls (Ishigaki) built from staggered individual granite blocks
  const blockGeo = new THREE.BoxGeometry(1, 1, 1);
  const blockSpecs: { pos: [number, number, number]; scale: [number, number, number]; rotY: number }[] = [];

  const addMasonryWall = (
    x0: number,
    z0: number,
    x1: number,
    z1: number,
    rows: number,
    topY: number,
    wallHeight: number,
    seedBase: number,
  ) => {
    const dx = x1 - x0;
    const dz = z1 - z0;
    const len = Math.hypot(dx, dz);
    const rotY = Math.atan2(-dz, dx);
    const rowH = wallHeight / rows;
    const nx = -dz / len;
    const nz = dx / len;

    for (let r = 0; r < rows; r++) {
      const y = topY - (r + 0.5) * rowH;
      // Traditional Japanese castle/shrine Ishigaki batter (wider at base)
      const batter = (r / rows) * 0.42;
      let cursor = (r % 2) * 0.45;
      let col = 0;
      while (cursor < len) {
        const hash = Math.abs(Math.sin(seedBase + r * 31.7 + col * 17.3));
        const bw = Math.min(len - cursor, 0.85 + hash * 0.55);
        if (bw < 0.25) break;
        const t = (cursor + bw * 0.5) / len;
        const bx = x0 + dx * t + nx * batter;
        const bz = z0 + dz * t + nz * batter;
        const depth = 1.05 + hash * 0.28;
        blockSpecs.push({
          pos: [bx, y, bz],
          scale: [bw - 0.03, rowH - 0.025, depth],
          rotY: rotY + (hash - 0.5) * 0.04,
        });
        cursor += bw;
        col++;
      }
    }
  };

  // Front left & right Ishigaki walls flanking the staircase top at z = 21.6
  addMasonryWall(-13.8, 21.6, -2.5, 21.6, 5, 0.06, 3.4, 11);
  addMasonryWall(2.5, 21.6, 13.8, 21.6, 5, 0.06, 3.4, 23);
  // Wing walls wrapping back along the hillside shoulders
  addMasonryWall(-13.8, 13.8, -13.8, 21.6, 4, 0.04, 2.8, 37);
  addMasonryWall(13.8, 21.6, 13.8, 13.8, 4, 0.04, 2.8, 51);

  const wallInst = new THREE.InstancedMesh(blockGeo, curbMat, blockSpecs.length);
  wallInst.receiveShadow = true;
  wallInst.castShadow = true;
  blockSpecs.forEach((b, idx) => {
    dummy.position.set(...b.pos);
    dummy.scale.set(...b.scale);
    dummy.rotation.set(0, b.rotY, 0);
    dummy.updateMatrix();
    wallInst.setMatrixAt(idx, dummy.matrix);
  });
  wallInst.instanceMatrix.needsUpdate = true;
  group.add(wallInst);

  // 3. Stylized Anime Shrine Pond Water at (-19.5, -0.35, 2.5) tucked cleanly inside bank ring
  const waterUniforms = {
    uTime: { value: 0 },
    uNightFactor: { value: 0 },
    uShallowColor: { value: new THREE.Color(0x4ba5ad) },
    uDeepColor: { value: new THREE.Color(0x215770) },
  };
  const pondGeo = new THREE.CircleGeometry(5.95, 40);
  pondGeo.rotateX(-Math.PI / 2);
  const pondMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: waterUniforms,
    vertexShader: /* glsl */ `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uTime;
      uniform float uNightFactor;
      uniform vec3 uShallowColor;
      uniform vec3 uDeepColor;
      varying vec2 vUv;

      void main() {
        vec2 centered = (vUv - 0.5) * 2.0;
        float r = length(centered);
        float ripple = sin(r * 16.0 - uTime * 1.8) * 0.5 + 0.5;
        float wave2 = sin(centered.x * 12.0 + uTime * 1.3) * cos(centered.y * 11.0 - uTime * 1.0);

        vec3 base = mix(uDeepColor, uShallowColor, smoothstep(0.15, 0.88, r));
        float sparkle = smoothstep(0.80, 0.96, ripple * 0.6 + wave2 * 0.4);
        base += vec3(0.35, 0.52, 0.58) * sparkle * (1.0 - uNightFactor * 0.55);

        // Soft night moonlight tint & smooth shoreline alpha fade (no harsh white rim seam)
        base *= mix(1.0, 0.45, uNightFactor);
        float edgeFade = 1.0 - smoothstep(0.82, 0.99, r);
        gl_FragColor = vec4(base, 0.82 * edgeFade);
      }
    `,
  });
  const pondMesh = new THREE.Mesh(pondGeo, pondMat);
  pondMesh.position.set(-19.5, -0.35, 2.5);
  group.add(pondMesh);

  // 3b. Human Village Moat Canal water ribbon at z ≈ 359 + Stone Entry Bridge leading to East Gate
  const canalGeo = new THREE.PlaneGeometry(156, 8.6, 24, 1);
  canalGeo.rotateX(-Math.PI / 2);
  const cPos = canalGeo.attributes.position;
  for (let i = 0; i < cPos.count; i++) {
    const lx = cPos.getX(i);
    cPos.setZ(i, cPos.getZ(i) + Math.sin(lx * 0.025) * 3.5);
  }
  canalGeo.computeVertexNormals();
  const canalMesh = new THREE.Mesh(canalGeo, pondMat);
  canalMesh.position.set(VILLAGE_OFFSET_X, -18.55, 359.0);
  group.add(canalMesh);

  // Stone entry bridge spanning the village moat canal right in front of East Gate (120, -18, 359)
  const bridgeDeck = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.36, 11.4), stepMat);
  bridgeDeck.position.set(VILLAGE_OFFSET_X, -17.95, 359.0);
  bridgeDeck.castShadow = true;
  bridgeDeck.receiveShadow = true;
  group.add(bridgeDeck);

  for (const side of [-1, 1]) {
    const rail = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.85, 11.4), curbMat);
    rail.position.set(VILLAGE_OFFSET_X + side * 3.25, -17.42, 359.0);
    rail.castShadow = true;
    rail.receiveShadow = true;
    group.add(rail);
  }

  // 3c. Vast Elliptical Misty Lake Water Surface at (330, -19.2, 540)
  const mistyLakeGeo = new THREE.CircleGeometry(1.0, 64);
  mistyLakeGeo.rotateX(-Math.PI / 2);
  mistyLakeGeo.scale(84.0, 1.0, 68.0);
  const mistyLakeMesh = new THREE.Mesh(mistyLakeGeo, pondMat);
  mistyLakeMesh.position.set(MISTY_LAKE_CENTER_X, -19.2, MISTY_LAKE_CENTER_Z);
  group.add(mistyLakeMesh);

  // 4. Distant Layered Gensokyo Mountain Ring (eliminates square map horizon cutoffs)
  const buildMountainRing = (
    radius: number,
    baseY: number,
    maxPeak: number,
    colorHex: number,
    seedOffset: number,
  ): THREE.Mesh => {
    const segs = 64;
    const positions: number[] = [];
    for (let i = 0; i < segs; i++) {
      const a0 = (i / segs) * Math.PI * 2;
      const a1 = ((i + 1) / segs) * Math.PI * 2;
      const peakH = (a: number) => {
        // Prominent Youkai Mountain silhouette to the northwest/west
        const youkaiBoost = Math.exp(-Math.pow(Math.atan2(Math.sin(a - 2.3), Math.cos(a - 2.3)), 2) * 3.5) * 38.0;
        const n =
          Math.abs(Math.sin(a * 3.0 + seedOffset)) * 0.55 +
          Math.abs(Math.cos(a * 7.0 - seedOffset * 1.7)) * 0.30 +
          Math.abs(Math.sin(a * 13.0 + seedOffset * 0.5)) * 0.15;
        return baseY + 14.0 + n * maxPeak + youkaiBoost;
      };

      const x0 = Math.cos(a0) * radius;
      const z0 = Math.sin(a0) * radius;
      const x1 = Math.cos(a1) * radius;
      const z1 = Math.sin(a1) * radius;
      const y0 = peakH(a0);
      const y1 = peakH(a1);

      // Facing inward toward origin
      positions.push(
        x0, baseY - 22, z0,
        x0, y0, z0,
        x1, y1, z1,
        x0, baseY - 22, z0,
        x1, y1, z1,
        x1, baseY - 22, z1,
      );
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    g.computeVertexNormals();
    const m = new THREE.MeshBasicMaterial({ color: colorHex, fog: true });
    return new THREE.Mesh(g, m);
  };

  const ringInner = buildMountainRing(620, -32, 62, 0x3f5e53, 0.6);
  ringInner.position.set(200, 0, 290);
  const ringOuter = buildMountainRing(820, -40, 96, 0x4b6478, 2.1);
  ringOuter.position.set(200, 0, 290);
  group.add(ringInner, ringOuter);

  return {
    group,
    update: (elapsed, nightFactor) => {
      waterUniforms.uTime.value = elapsed;
      waterUniforms.uNightFactor.value = nightFactor;
    },
  };
}
