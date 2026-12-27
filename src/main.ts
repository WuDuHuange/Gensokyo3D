import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { AssetLoader } from './core/assets';
import { LightingRig } from './core/lighting';
import { MaterialRegistry } from './core/palette';
import { createShrineTerrain, getShrineHeight } from './core/terrain';
import {
  loadShrineCopy,
  SHRINE_CAMERA_PRESETS,
  type ShrineCopyData,
} from './gameplay/shrineInteract';
import './style.css';

const container = document.getElementById('app')!;

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
container.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(
  48,
  window.innerWidth / window.innerHeight,
  0.1,
  320,
);
camera.position.set(14.5, 7.5, 23.0);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.49;
controls.target.set(0, 2.8, 3.0);

const materials = new MaterialRegistry();
const lighting = new LightingRig(scene, materials);
const assetLoader = new AssetLoader(materials);

// 1. Continuous flattened highland terrain
scene.add(createShrineTerrain());

// 2. Flagstone approach slabs flush on the flattened y=0 precinct
const flagstoneMat = materials.get('MAT_STONE_LIGHT')!;
for (let i = 0; i < 16; i++) {
  const slab = new THREE.Mesh(
    new THREE.BoxGeometry(3.2, 0.1, 1.05),
    flagstoneMat,
  );
  slab.position.set(0, 0.03, 5.2 + i * 1.18);
  slab.receiveShadow = true;
  scene.add(slab);
}

// 3. Drifting sakura petals particle system
const petalCount = 240;
const petalPositions = new Float32Array(petalCount * 3);
const petalSpeeds = new Float32Array(petalCount);
for (let i = 0; i < petalCount; i++) {
  petalPositions[i * 3] = (Math.sin(i * 12.9898) * 43758.5453 % 1) * 42;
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
  opacity: 0.85,
});
const petals = new THREE.Points(petalGeo, petalMat);
scene.add(petals);

// Camera smooth flight target (for check-in teleport)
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

// Setup check-ins & Omikuji interaction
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
  // Smoothly fly camera to face the wooden notice board at [-4.9, 0, 9.2]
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

async function loadHakureiShrine(): Promise<void> {
  const mount = async (
    url: string,
    pos: [number, number, number],
    rotY = 0,
    scale = 1,
  ): Promise<void> => {
    const { root, lightAnchors } = await assetLoader.loadGLB(url);
    root.position.set(pos[0], pos[1], pos[2]);
    root.rotation.y = rotY;
    root.scale.setScalar(scale);
    root.updateMatrixWorld(true);
    scene.add(root);

    const worldPos = new THREE.Vector3();
    for (const localAnchor of lightAnchors) {
      worldPos.copy(localAnchor).applyMatrix4(root.matrixWorld);
      lighting.registerNightLamp(worldPos.clone());
    }
  };

  // Load main shrine structures, approach lanterns, and Batch-1 precinct props (per Yan's spec)
  await Promise.all([
    mount('./assets/models/hakurei_shrine_hall.glb', [0, 0, 0]),
    mount('./assets/models/hakurei_torii.glb', [0, 0, 14.0]),
    mount('./assets/models/stone_lantern_sample.glb', [-3.4, 0, 7.2]),
    mount('./assets/models/stone_lantern_sample.glb', [3.4, 0, 7.2]),
    mount('./assets/models/stone_lantern_sample.glb', [-3.4, 0, 11.4]),
    mount('./assets/models/stone_lantern_sample.glb', [3.4, 0, 11.4]),
    // Batch-1 props crafted by Que per SHRINE_PROPS_SPEC_01.md
    mount('./assets/models/ema_rack.glb', [-8.4, 0, 4.4], 0),
    mount('./assets/models/omikuji_stand.glb', [5.5, 0, 6.1], -0.22),
    mount('./assets/models/shrine_bench.glb', [9.0, 0, 4.2], -Math.PI / 2),
    mount('./assets/models/shrine_bench.glb', [-8.6, 0, 7.8], Math.PI / 2),
    mount('./assets/models/sake_barrels.glb', [-8.3, 0, 0.8], Math.PI / 2),
    // Batch-2 props completing all 8 Route-A shrine props (incl. LIGHT_CHOZUYA)
    mount('./assets/models/chozuya.glb', [-5.9, 0, 12.4], Math.PI / 2),
    mount('./assets/models/notice_board.glb', [-4.9, 0, 9.2], 0.35),
    mount('./assets/models/broom_leaves.glb', [7.4, 0, 10.6], -0.5),
    mount('./assets/models/wooden_fence.glb', [2.55, 0, 9.4], -Math.PI / 2),
    mount('./assets/models/wooden_fence.glb', [2.55, 0, 11.4], -Math.PI / 2),
    mount('./assets/models/wooden_fence.glb', [-2.55, 0, 9.4], Math.PI / 2),
    mount('./assets/models/wooden_fence.glb', [-2.55, 0, 11.4], Math.PI / 2),
  ]);

  // Populate Sakura grove behind and flanking the shrine, grounded onto terrain
  const sakuraTemplate = (await assetLoader.loadGLB('./assets/models/hakurei_sakura_tree.glb')).root;
  const sakuraPlacements: [number, number, number, number][] = [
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
  ];
  for (const [x, z, rotY, scl] of sakuraPlacements) {
    const clone = sakuraTemplate.clone(true);
    clone.position.set(x, getShrineHeight(x, z) - 0.08, z);
    clone.rotation.y = rotY;
    clone.scale.setScalar(scl);
    scene.add(clone);
  }

  // Populate ancient Japanese Cedars framing the approach and outer hillside
  const cedarTemplate = (await assetLoader.loadGLB('./assets/models/hakurei_cedar_tree.glb')).root;
  const cedarPlacements: [number, number, number, number][] = [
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
  ];
  for (const [x, z, rotY, scl] of cedarPlacements) {
    const clone = cedarTemplate.clone(true);
    clone.position.set(x, getShrineHeight(x, z) - 0.12, z);
    clone.rotation.y = rotY;
    clone.scale.setScalar(scl);
    scene.add(clone);
  }

  lighting.setTimeOfDay(currentHour);
}

void loadHakureiShrine();

// WASD camera movement (cancels auto-flight when user takes control)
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

const clock = new THREE.Clock();
const forward = new THREE.Vector3();
const right = new THREE.Vector3();
const move = new THREE.Vector3();

function animate(): void {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.1);
  const elapsed = clock.elapsedTime;

  // Smooth camera flight to selected check-in point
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

  // Animate gently falling sakura petals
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
  renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
