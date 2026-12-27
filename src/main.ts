import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { AssetLoader } from './core/assets';
import { buildInstancedPropGroup, type InstanceTransform } from './core/instancing';
import { LightingRig } from './core/lighting';
import { MaterialRegistry, type RenderStyle } from './core/palette';
import { createShrineTerrain, getShrineHeight } from './core/terrain';
import {
  loadShrineCopy,
  SHRINE_CAMERA_PRESETS,
  type ShrineCopyData,
} from './gameplay/shrineInteract';
import './style.css';

const container = document.getElementById('app')!;

const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 1.75));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.06;
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(
  48,
  window.innerWidth / window.innerHeight,
  0.1,
  360,
);
camera.position.set(14.5, 7.5, 23.0);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.49;
controls.target.set(0, 2.8, 3.0);

// Post-processing chain: RenderPass -> Soft Anime UnrealBloomPass -> OutputPass
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.32,
  0.65,
  0.86,
);
composer.addPass(bloomPass);
composer.addPass(new OutputPass());
let bloomEnabled = true;

const materials = new MaterialRegistry();
const lighting = new LightingRig(scene, materials);
const assetLoader = new AssetLoader(materials);

// 1. Continuous flattened highland terrain (supports Anime Toon & PBR switching)
const terrain = createShrineTerrain(materials.getGradientMap());
scene.add(terrain.mesh);

// 2. Flagstone approach slabs batched into a single InstancedMesh (1 draw call)
const flagstoneGeo = new THREE.BoxGeometry(3.2, 0.1, 1.05);
const flagstoneMat = materials.get('MAT_STONE_LIGHT')!;
const flagstoneInst = new THREE.InstancedMesh(flagstoneGeo, flagstoneMat, 16);
flagstoneInst.receiveShadow = true;
const slabDummy = new THREE.Object3D();
for (let i = 0; i < 16; i++) {
  slabDummy.position.set(0, 0.03, 5.2 + i * 1.18);
  slabDummy.updateMatrix();
  flagstoneInst.setMatrixAt(i, slabDummy.matrix);
}
flagstoneInst.instanceMatrix.needsUpdate = true;
scene.add(flagstoneInst);

// 3. Drifting sakura petals particle system
const petalCount = 240;
const petalPositions = new Float32Array(petalCount * 3);
const petalSpeeds = new Float32Array(petalCount);
for (let i = 0; i < petalCount; i++) {
  petalPositions[i * 3] = ((Math.sin(i * 12.9898) * 43758.5453) % 1) * 42;
  petalPositions[i * 3 + 1] = 1.0 + Math.abs(Math.sin(i * 78.233)) * 12.0;
  petalPositions[i * 3 + 2] = -14 + Math.abs(Math.cos(i * 39.425)) * 38;
  petalSpeeds[i] = 0.45 + (i % 7) * 0.11;
}
const petalGeo = new THREE.BufferGeometry();
petalGeo.setAttribute('position', new THREE.BufferAttribute(petalPositions, 3));
const petalMat = new THREE.PointsMaterial({
  color: 0xffd1dc,
  size: 0.16,
  transparent: true,
  opacity: 0.88,
});
const petals = new THREE.Points(petalGeo, petalMat);
scene.add(petals);

// Camera smooth flight target
let flyTargetPos: THREE.Vector3 | null = null;
let flyTargetLook: THREE.Vector3 | null = null;

// HUD & time bindings
const timeSlider = document.getElementById('time-slider') as HTMLInputElement;
const timeLabel = document.getElementById('time-label')!;
let currentHour = 16.8;

function updateTime(hour: number): void {
  currentHour = hour;
  timeSlider.value = String(hour);
  const h = Math.floor(hour) % 24;
  const m = Math.round((hour - Math.floor(hour)) * 60) % 60;
  timeLabel.textContent = `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
  lighting.setTimeOfDay(hour);
}

timeSlider.addEventListener('input', () => updateTime(Number(timeSlider.value)));
document.getElementById('btn-day')?.addEventListener('click', () => updateTime(11.5));
document.getElementById('btn-dusk')?.addEventListener('click', () => updateTime(17.6));
document.getElementById('btn-night')?.addEventListener('click', () => updateTime(21.5));
updateTime(16.8);

// Render style & Bloom toggles
const btnStyle = document.getElementById('btn-style')!;
const btnBloom = document.getElementById('btn-bloom')!;

btnStyle.addEventListener('click', () => {
  const nextStyle: RenderStyle = materials.getStyle() === 'anime' ? 'pbr' : 'anime';
  materials.applyStyleToScene(scene, nextStyle);
  terrain.setStyle(nextStyle);
  btnStyle.textContent = nextStyle === 'anime' ? '渲染：二次元' : '渲染：PBR写实';
  btnStyle.classList.toggle('active-toggle', nextStyle === 'anime');
});

btnBloom.addEventListener('click', () => {
  bloomEnabled = !bloomEnabled;
  btnBloom.textContent = bloomEnabled ? '泛光：开' : '泛光：关';
  btnBloom.classList.toggle('active-toggle', bloomEnabled);
});

// Info Card UI
const infoCard = document.getElementById('info-card')!;
const cardBadge = document.getElementById('card-badge')!;
const cardTitle = document.getElementById('card-title')!;
const cardSubtitle = document.getElementById('card-subtitle')!;
const cardBody = document.getElementById('card-body')!;
const cardExtra = document.getElementById('card-extra')!;
document.getElementById('card-close')?.addEventListener('click', () => {
  infoCard.classList.add('hidden');
});

function showCard(badge: string, title: string, subtitle: string, body: string, extra: string): void {
  cardBadge.textContent = badge;
  cardTitle.textContent = title;
  cardSubtitle.textContent = subtitle;
  cardBody.textContent = body;
  cardExtra.textContent = extra;
  infoCard.classList.remove('hidden');
}

// Check-ins, Omikuji, and Notice Board
let shrineCopy: ShrineCopyData | null = null;
const visitedCheckins = new Set<string>();
const checkinList = document.getElementById('checkin-list')!;
const checkinCount = document.getElementById('checkin-count')!;

void loadShrineCopy().then((data) => {
  shrineCopy = data;
  checkinList.innerHTML = '';
  for (const item of data.checkins) {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'checkin-btn';
    btn.textContent = item.name;
    btn.addEventListener('click', () => {
      visitedCheckins.add(item.id);
      btn.classList.add('visited');
      checkinCount.textContent = String(visitedCheckins.size);

      const preset = SHRINE_CAMERA_PRESETS[item.id];
      if (preset) {
        flyTargetPos = new THREE.Vector3(...preset.pos);
        flyTargetLook = new THREE.Vector3(...preset.target);
      }

      const isNight = currentHour >= 18.5 || currentHour <= 5.5;
      showCard(
        isNight ? '夜游打卡' : '境内打卡',
        item.name,
        item.subtitle,
        item.description,
        isNight ? `🌙 ${item.nightNote}` : '☀️ 切换「夜景真灯」可解锁夜晚专属感受',
      );
    });
    checkinList.appendChild(btn);
  }
});

let omikujiCursor = 0;
document.getElementById('btn-omikuji')?.addEventListener('click', () => {
  if (!shrineCopy || shrineCopy.omikuji.length === 0) return;
  const pick = shrineCopy.omikuji[omikujiCursor % shrineCopy.omikuji.length];
  omikujiCursor++;
  const preset = SHRINE_CAMERA_PRESETS.checkin_saisenbako;
  flyTargetPos = new THREE.Vector3(...preset.pos);
  flyTargetLook = new THREE.Vector3(...preset.target);
  showCard(
    `神签 · ${pick.rank}`,
    pick.title,
    `「${pick.poem}」`,
    pick.advice,
    omikujiCursor >= 2
      ? '🪙 赛钱落箱——别忘了去西侧绘马架看看哦'
      : '🪙 叮当——赛钱落入了博丽神社的木箱中',
  );
});

let noticeCursor = 0;
document.getElementById('btn-notice')?.addEventListener('click', () => {
  if (!shrineCopy || shrineCopy.noticeBoard.length === 0) return;
  const item = shrineCopy.noticeBoard[noticeCursor % shrineCopy.noticeBoard.length];
  noticeCursor++;
  flyTargetPos = new THREE.Vector3(-2.6, 1.9, 11.9);
  flyTargetLook = new THREE.Vector3(-4.9, 1.35, 9.2);
  showCard(
    `境内告示 ${((noticeCursor - 1) % shrineCopy.noticeBoard.length) + 1}/${shrineCopy.noticeBoard.length}`,
    item.title,
    '博丽神社境内木牌',
    item.body,
    '再次点击「📜 告示」可翻看下一张手写告示',
  );
});

async function mountBatched(url: string, placements: InstanceTransform[]): Promise<void> {
  const asset = await assetLoader.loadGLB(url);
  const { group, worldLightAnchors } = buildInstancedPropGroup(asset, placements);
  scene.add(group);
  for (const pos of worldLightAnchors) {
    lighting.registerNightLamp(pos);
  }
}

async function loadHakureiShrine(): Promise<void> {
  const sakuraPlacements: InstanceTransform[] = [
    [-9.5, -5.5, 0.4, 1.15],
    [-12.5, 1.5, 1.8, 1.05],
    [9.8, -5.2, 2.5, 1.2],
    [12.8, 2.2, 0.9, 1.0],
    [-6.2, -9.8, 3.1, 1.25],
    [5.8, -10.2, 1.2, 1.18],
    [0.5, -12.5, 4.0, 1.3],
    [-14.5, -9.0, 2.2, 1.1],
    [14.2, -8.5, 5.1, 1.12],
    [-8.5, 10.5, 1.5, 0.95],
    [8.8, 10.8, 4.4, 0.98],
  ].map(([x, z, rotY, scale]) => ({ x, y: getShrineHeight(x, z) - 0.08, z, rotY, scale }));

  const cedarPlacements: InstanceTransform[] = [
    [-10.5, 17.5, 0.3, 1.15],
    [10.5, 17.5, 2.1, 1.2],
    [-16.0, 11.0, 1.1, 1.25],
    [16.2, 11.5, 3.8, 1.18],
    [-19.5, 2.0, 0.7, 1.3],
    [19.5, 1.5, 4.5, 1.28],
    [-18.0, -14.0, 2.6, 1.35],
    [18.5, -14.5, 5.2, 1.32],
    [-9.5, -17.5, 1.9, 1.4],
    [9.2, -17.8, 3.3, 1.38],
    [-22.0, -6.5, 0.2, 1.25],
    [22.5, -6.0, 2.9, 1.22],
    [-13.5, 23.0, 1.4, 1.1],
    [13.8, 22.8, 4.1, 1.12],
  ].map(([x, z, rotY, scale]) => ({ x, y: getShrineHeight(x, z) - 0.12, z, rotY, scale }));

  // All assets merged by material and instanced to keep draw calls minimal for open-world scaling
  await Promise.all([
    mountBatched('./assets/models/hakurei_shrine_hall.glb', [{ x: 0, y: 0, z: 0 }]),
    mountBatched('./assets/models/hakurei_torii.glb', [{ x: 0, y: 0, z: 14.0 }]),
    mountBatched('./assets/models/stone_lantern_sample.glb', [
      { x: -3.4, y: 0, z: 7.2 },
      { x: 3.4, y: 0, z: 7.2 },
      { x: -3.4, y: 0, z: 11.4 },
      { x: 3.4, y: 0, z: 11.4 },
    ]),
    mountBatched('./assets/models/ema_rack.glb', [{ x: -8.4, y: 0, z: 4.4, rotY: 0 }]),
    mountBatched('./assets/models/omikuji_stand.glb', [{ x: 5.5, y: 0, z: 6.1, rotY: -0.22 }]),
    mountBatched('./assets/models/shrine_bench.glb', [
      { x: 9.0, y: 0, z: 4.2, rotY: -Math.PI / 2 },
      { x: -8.6, y: 0, z: 7.8, rotY: Math.PI / 2 },
    ]),
    mountBatched('./assets/models/sake_barrels.glb', [{ x: -8.3, y: 0, z: 0.8, rotY: Math.PI / 2 }]),
    mountBatched('./assets/models/chozuya.glb', [{ x: -5.9, y: 0, z: 12.4, rotY: Math.PI / 2 }]),
    mountBatched('./assets/models/notice_board.glb', [{ x: -4.9, y: 0, z: 9.2, rotY: 0.35 }]),
    mountBatched('./assets/models/broom_leaves.glb', [{ x: 7.4, y: 0, z: 10.6, rotY: -0.5 }]),
    mountBatched('./assets/models/wooden_fence.glb', [
      { x: 2.55, y: 0, z: 9.4, rotY: -Math.PI / 2 },
      { x: 2.55, y: 0, z: 11.4, rotY: -Math.PI / 2 },
      { x: -2.55, y: 0, z: 9.4, rotY: Math.PI / 2 },
      { x: -2.55, y: 0, z: 11.4, rotY: Math.PI / 2 },
    ]),
    mountBatched('./assets/models/hakurei_sakura_tree.glb', sakuraPlacements),
    mountBatched('./assets/models/hakurei_cedar_tree.glb', cedarPlacements),
  ]);

  lighting.setTimeOfDay(currentHour);
}

void loadHakureiShrine();

// WASD camera movement
const keys = new Set<string>();
window.addEventListener('keydown', (e) => {
  keys.add(e.key.toLowerCase());
  flyTargetPos = null;
  flyTargetLook = null;
});
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
controls.addEventListener('start', () => {
  flyTargetPos = null;
  flyTargetLook = null;
});

// Performance telemetry HUD
const perfFps = document.getElementById('perf-fps')!;
const perfCalls = document.getElementById('perf-calls')!;
const perfTris = document.getElementById('perf-tris')!;
const perfLamps = document.getElementById('perf-lamps')!;
let frames = 0;
let perfAccum = 0;

const clock = new THREE.Clock();
const forward = new THREE.Vector3();
const right = new THREE.Vector3();
const move = new THREE.Vector3();

function animate(): void {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.1);
  const elapsed = clock.elapsedTime;

  if (flyTargetPos && flyTargetLook) {
    const alpha = 1 - Math.exp(-4.5 * dt);
    camera.position.lerp(flyTargetPos, alpha);
    controls.target.lerp(flyTargetLook, alpha);
    if (camera.position.distanceTo(flyTargetPos) < 0.08) {
      flyTargetPos = null;
      flyTargetLook = null;
    }
  }

  if (keys.size > 0) {
    camera.getWorldDirection(forward);
    forward.y = 0;
    forward.normalize();
    right.crossVectors(forward, camera.up).normalize();
    move.set(0, 0, 0);
    if (keys.has('w')) move.add(forward);
    if (keys.has('s')) move.sub(forward);
    if (keys.has('d')) move.add(right);
    if (keys.has('a')) move.sub(right);
    if (move.lengthSq() > 0) {
      move.normalize().multiplyScalar(10 * dt);
      camera.position.add(move);
      controls.target.add(move);
    }
  }

  // Animate falling sakura petals
  const pAttr = petalGeo.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < petalCount; i++) {
    let x = pAttr.getX(i) + Math.sin(elapsed * 0.8 + i) * 0.35 * dt;
    let y = pAttr.getY(i) - petalSpeeds[i] * dt;
    let z = pAttr.getZ(i) + 0.45 * dt;
    if (y < 0.2) {
      y = 10.5 + (i % 5);
      x = ((i * 7.3) % 36) - 18;
      z = ((i * 11.1) % 32) - 12;
    }
    pAttr.setXYZ(i, x, y, z);
  }
  pAttr.needsUpdate = true;

  controls.update();
  lighting.updateLightPool(controls.target);

  if (bloomEnabled) {
    composer.render();
  } else {
    renderer.render(scene, camera);
  }

  // Update telemetry twice per second
  frames++;
  perfAccum += dt;
  if (perfAccum >= 0.5) {
    const fps = Math.round(frames / perfAccum);
    perfFps.textContent = `${fps} FPS`;
    perfCalls.textContent = `${renderer.info.render.calls} Calls`;
    perfTris.textContent = `${(renderer.info.render.triangles / 1000).toFixed(1)}k Tris`;
    perfLamps.textContent = `${lighting.getActiveLampCount()}/${lighting.getTotalAnchorCount()} Lamps`;
    frames = 0;
    perfAccum = 0;
  }
}
animate();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  composer.setSize(window.innerWidth, window.innerHeight);
});
