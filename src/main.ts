import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { Pass } from 'three/examples/jsm/postprocessing/Pass.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { AssetLoader } from './core/assets';
import { createShrineSurroundings } from './core/environment';
import { buildInstancedPropGroup, type InstanceTransform } from './core/instancing';
import { LightingRig } from './core/lighting';
import { MaterialRegistry, type RenderStyle } from './core/palette';
import {
  createShrineTerrain,
  getApproachStairProfileY,
  getEastRoadCenterX,
  getShrineHeight,
  VILLAGE_OFFSET_X,
} from './core/terrain';
import { FirstPersonWalker } from './core/walker';
import { WeatherSystem, type WeatherMode } from './core/weather';
import { WorldChunkManager } from './core/worldChunks';
import {
  loadShrineCopy,
  SHRINE_CAMERA_PRESETS,
  type ShrineCopyData,
} from './gameplay/shrineInteract';
import { StageDirector } from './studio/stageDirector';
import { GensokyoMinimap } from './ui/minimap';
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
  1650,
);
// Heroic low-angle camera framing (avoids miniature tilt-shift sandtable feel)
camera.position.set(6.8, 3.2, 22.8);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;
controls.target.set(0, 3.6, 1.5);

// Capture true 3D scene draw calls & triangles right after RenderPass (before Bloom/OutputPass)
let sceneDrawCalls = 0;
let sceneTriangles = 0;
class StatsCapturePass extends Pass {
  constructor() {
    super();
    this.needsSwap = false;
  }
  override render(r: THREE.WebGLRenderer): void {
    sceneDrawCalls = r.info.render.calls;
    sceneTriangles = r.info.render.triangles;
  }
}

// Post-processing chain: RenderPass -> StatsCapture -> Gentle Anime Bloom -> OutputPass
const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new StatsCapturePass());
const bloomPass = new UnrealBloomPass(
  new THREE.Vector2(window.innerWidth, window.innerHeight),
  0.14,
  0.42,
  0.96,
);
composer.addPass(bloomPass);
composer.addPass(new OutputPass());
let bloomEnabled = true;

const materials = new MaterialRegistry();
const lighting = new LightingRig(scene, materials);
const weather = new WeatherSystem(scene);
const assetLoader = new AssetLoader(materials);
const walker = new FirstPersonWalker(renderer.domElement);
const studio = new StageDirector(scene, camera, controls, renderer.domElement);
const labelLayer = document.getElementById('label-layer');
const chunkManager = new WorldChunkManager(scene, assetLoader, lighting, labelLayer);
chunkManager.registerChunk('./assets/data/chunks/human_village_east.json', [VILLAGE_OFFSET_X, 395], 540);
chunkManager.registerChunk('./assets/data/chunks/misty_lake_sdm.json', [375, 538], 560);
const minimap = new GensokyoMinimap(document.getElementById('minimap-canvas') as HTMLCanvasElement);

// 1. Continuous multi-zone highland terrain & surrounding environment
const terrain = createShrineTerrain(materials.getGradientMap());
scene.add(terrain.mesh);

const surroundings = createShrineSurroundings(materials);
scene.add(surroundings.group);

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

// 3. Soft procedural sakura petal sprite texture (replaces harsh square quads)
function createPetalTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 32;
  c.height = 32;
  const ctx = c.getContext('2d')!;
  ctx.clearRect(0, 0, 32, 32);
  ctx.fillStyle = '#ffd5e2';
  ctx.beginPath();
  ctx.moveTo(16, 4);
  ctx.bezierCurveTo(26, 6, 28, 22, 16, 28);
  ctx.bezierCurveTo(4, 22, 6, 6, 16, 4);
  ctx.fill();
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

const petalCount = 220;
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
  map: createPetalTexture(),
  size: 0.24,
  transparent: true,
  alphaTest: 0.08,
  depthWrite: false,
  opacity: 0.9,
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
  btnStyle.textContent = nextStyle === 'anime' ? '二次元' : 'PBR写实';
  btnStyle.classList.toggle('active-toggle', nextStyle === 'anime');
});

btnBloom.addEventListener('click', () => {
  bloomEnabled = !bloomEnabled;
  btnBloom.textContent = bloomEnabled ? '泛光：开' : '泛光：关';
  btnBloom.classList.toggle('active-toggle', bloomEnabled);
});

// 5-mode dynamic weather toggles (Clear / Misty / Rain / Snow / Scarlet Mist)
const weatherButtons: [WeatherMode, HTMLElement][] = [
  ['clear', document.getElementById('btn-w-clear')!],
  ['misty', document.getElementById('btn-w-misty')!],
  ['rain', document.getElementById('btn-w-rain')!],
  ['snow', document.getElementById('btn-w-snow')!],
  ['scarlet', document.getElementById('btn-w-scarlet')!],
];
for (const [mode, btn] of weatherButtons) {
  btn.addEventListener('click', () => {
    weather.setMode(mode);
    lighting.setWeatherAtmosphere(weather.getAtmosphere());
    for (const [m, b] of weatherButtons) {
      b.classList.toggle('active-toggle', m === mode);
    }
  });
}

// Region quick-teleport controls (seamless open-world travel across 3 major regions)
const btnRegShrine = document.getElementById('btn-region-shrine')!;
const btnRegVillage = document.getElementById('btn-region-village')!;
const btnRegLake = document.getElementById('btn-region-lake')!;
const btnRegSdm = document.getElementById('btn-region-sdm')!;

function flyToRegion(
  activeBtn: HTMLElement,
  pos: [number, number, number],
  look: [number, number, number],
): void {
  if (walker.isActive()) toggleWalkMode();
  infoCard.classList.add('hidden');
  flyTargetPos = new THREE.Vector3(...pos);
  flyTargetLook = new THREE.Vector3(...look);
  for (const b of [btnRegShrine, btnRegVillage, btnRegLake, btnRegSdm]) {
    b.classList.toggle('active-toggle', b === activeBtn);
  }
}

// Low-angle human-scale viewpoints to convey monumental architecture & mountains
btnRegShrine.addEventListener('click', () => flyToRegion(btnRegShrine, [6.8, 3.2, 22.8], [0, 3.6, 1.5]));
btnRegVillage.addEventListener('click', () =>
  flyToRegion(btnRegVillage, [VILLAGE_OFFSET_X + 1.8, -15.2, 355.5], [VILLAGE_OFFSET_X, -14.2, 405.0]),
);
btnRegLake.addEventListener('click', () =>
  flyToRegion(btnRegLake, [246.0, -15.4, 545.5], [448.0, -2.0, 535.0]),
);
btnRegSdm.addEventListener('click', () =>
  flyToRegion(btnRegSdm, [401.0, -12.6, 543.0], [456.0, 1.5, 535.0]),
);

// Walker (T key), Studio Panel, and Clean Screen (H key) controls
const btnWalk = document.getElementById('btn-walk')!;
const btnStudioToggle = document.getElementById('btn-studio-toggle')!;
const btnClean = document.getElementById('btn-clean')!;
const studioPanel = document.getElementById('studio-panel')!;
const kfCountEl = document.getElementById('kf-count')!;
const btnActorPov = document.getElementById('btn-actor-pov')!;
const btnPlayKf = document.getElementById('btn-play-kf')!;
const fovSlider = document.getElementById('fov-slider') as HTMLInputElement;
const fovLabel = document.getElementById('fov-label')!;
const actorFileInput = document.getElementById('actor-file-input') as HTMLInputElement;

function toggleWalkMode(): void {
  if (walker.isActive()) {
    walker.exit();
    controls.enabled = true;
    btnWalk.classList.remove('active-toggle');
    btnWalk.textContent = '🚶 步行';
  } else {
    if (studio.isPovActive()) studio.toggleActorPov();
    flyTargetPos = null;
    flyTargetLook = null;
    controls.enabled = false;
    walker.enterFromCamera(camera, controls.target);
    btnWalk.classList.add('active-toggle');
    btnWalk.textContent = '🦅 退出';
  }
}

function toggleCleanMode(): void {
  const isClean = document.body.classList.toggle('clean-mode');
  studio.setGizmoVisible(!isClean && !studioPanel.classList.contains('hidden'));
}

btnWalk.addEventListener('click', toggleWalkMode);
btnClean.addEventListener('click', toggleCleanMode);
btnStudioToggle.addEventListener('click', () => {
  const hidden = studioPanel.classList.toggle('hidden');
  btnStudioToggle.classList.toggle('active-toggle', !hidden);
  studio.setGizmoVisible(!hidden);
});

studio.setStateListener(() => {
  kfCountEl.textContent = String(studio.keyframes.length);
  btnActorPov.classList.toggle('active-toggle', studio.isPovActive());
  btnPlayKf.classList.toggle('active-toggle', studio.isPlayingTrack());
});

document.getElementById('btn-spawn-actor')?.addEventListener('click', () => {
  studio.spawnTestActor();
});
document.getElementById('btn-import-actor')?.addEventListener('click', () => {
  actorFileInput.click();
});
actorFileInput.addEventListener('change', () => {
  const file = actorFileInput.files?.[0];
  if (file) void studio.importLocalModel(file);
  actorFileInput.value = '';
});
document.getElementById('btn-gizmo-move')?.addEventListener('click', () => studio.setGizmoMode('translate'));
document.getElementById('btn-gizmo-rot')?.addEventListener('click', () => studio.setGizmoMode('rotate'));
btnActorPov.addEventListener('click', () => {
  if (walker.isActive()) toggleWalkMode();
  studio.toggleActorPov();
});
document.getElementById('btn-add-kf')?.addEventListener('click', () => studio.addKeyframe());
btnPlayKf.addEventListener('click', () => {
  if (walker.isActive()) toggleWalkMode();
  studio.togglePlayTrack();
});
document.getElementById('btn-clear-studio')?.addEventListener('click', () => {
  studio.clearActors();
  studio.clearKeyframes();
});

fovSlider.addEventListener('input', () => {
  const fov = Number(fovSlider.value);
  camera.fov = fov;
  camera.updateProjectionMatrix();
  fovLabel.textContent = `${fov}°`;
});

// Drag-and-drop local GLB/GLTF onto the viewport
window.addEventListener('dragover', (e) => e.preventDefault());
window.addEventListener('drop', (e) => {
  e.preventDefault();
  const file = e.dataTransfer?.files?.[0];
  if (file && /\.(glb|gltf)$/i.test(file.name)) {
    studioPanel.classList.remove('hidden');
    btnStudioToggle.classList.add('active-toggle');
    void studio.importLocalModel(file);
  }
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
const checkinTotal = document.getElementById('checkin-total')!;

void loadShrineCopy().then((data) => {
  shrineCopy = data;
  checkinTotal.textContent = String(data.checkins.length);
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
  for (const anchor of worldLightAnchors) {
    lighting.registerNightLamp(anchor.position, anchor.name);
  }
}

async function loadHakureiShrine(): Promise<void> {
  const sakuraPlacements: InstanceTransform[] = [
    // Moved clear of the backyard storehouse (-10.5, -6.2) to prevent roof clipping
    [-15.8, -9.2, 0.4, 1.15],
    [-12.8, 1.8, 1.8, 1.05],
    [9.8, -5.2, 2.5, 1.2],
    [12.8, 2.2, 0.9, 1.0],
    [-6.2, -10.5, 3.1, 1.25],
    [5.8, -10.2, 1.2, 1.18],
    [0.5, -12.5, 4.0, 1.3],
    [-14.5, -12.5, 2.2, 1.1],
    [14.2, -8.5, 5.1, 1.12],
    [-8.5, 10.5, 1.5, 0.95],
    [8.8, 10.8, 4.4, 0.98],
    // Additional Sakura crowning the Northeast Overlook terrace & pond bank
    [18.5, -18.5, 0.8, 1.32],
    [13.2, -16.8, 2.7, 1.18],
    [-24.2, -1.5, 3.5, 1.15],
  ].map(([x, z, rotY, scale]) => ({ x, y: getShrineHeight(x, z) - 0.08, z, rotY, scale }));

  // Split ancient cedars between realistic Variant A and gnarled forked Variant B + line the 290m curved road
  const rawCedarCoords: [number, number, number, number][] = [
    [-13.0, 17.5, 0.3, 1.15],
    [13.0, 17.5, 2.1, 1.2],
    [-16.0, 11.0, 1.1, 1.25],
    [16.2, 11.5, 3.8, 1.18],
    [-25.5, 2.0, 0.7, 1.3],
    [19.5, 1.5, 4.5, 1.28],
    [-18.0, -14.0, 2.6, 1.35],
    [18.5, -14.5, 5.2, 1.32],
    [-9.5, -17.5, 1.9, 1.4],
    [9.2, -17.8, 3.3, 1.38],
    [-22.0, -6.5, 0.2, 1.25],
    [22.5, -6.0, 2.9, 1.22],
    [-13.5, 23.0, 1.4, 1.1],
    [13.8, 22.8, 4.1, 1.12],
    [-6.8, 28.0, 0.6, 1.22],
    [6.8, 28.5, 2.2, 1.24],
    [-7.0, 36.0, 1.4, 1.28],
    [7.0, 36.5, 4.0, 1.26],
    [-7.2, 45.0, 3.1, 1.32],
    [7.4, 45.5, 0.9, 1.30],
    [-7.0, 54.0, 2.5, 1.34],
    [7.2, 54.5, 5.1, 1.32],
    [-7.4, 64.0, 1.1, 1.36],
    [7.6, 64.5, 3.7, 1.34],
    [-8.8, 73.5, 4.6, 1.28],
    [9.0, 74.0, 0.4, 1.30],
    [-13.5, 48.0, 2.0, 1.42],
    [14.0, 50.0, 4.3, 1.40],
    [-14.5, 66.0, 0.8, 1.44],
    [14.8, 68.0, 3.0, 1.42],
    [-27.5, 6.5, 1.7, 1.35],
    [-26.0, -4.5, 3.9, 1.38],
    [25.5, -12.0, 2.4, 1.42],
    [-4.0, -24.5, 1.2, 1.48],
    [5.0, -25.5, 4.7, 1.45],
  ];

  // Add lush curved mountain-road cedars and roadside stone lanterns from z=92 to z=342
  const roadLanterns: InstanceTransform[] = [];
  for (let z = 94; z <= 340; z += 22) {
    const cx = getEastRoadCenterX(z);
    rawCedarCoords.push([cx - 10.5, z, (z * 0.17) % 6.28, 1.18 + ((z % 3) * 0.1)]);
    rawCedarCoords.push([cx + 10.8, z + 6, (z * 0.29) % 6.28, 1.22 + ((z % 4) * 0.08)]);
    if (z % 44 === 6) {
      roadLanterns.push({ x: cx - 5.2, y: getShrineHeight(cx - 5.2, z), z });
      roadLanterns.push({ x: cx + 5.2, y: getShrineHeight(cx + 5.2, z), z });
    }
  }

  const cedarPlacementsA: InstanceTransform[] = [];
  const cedarPlacementsB: InstanceTransform[] = [];
  rawCedarCoords.forEach(([x, z, rotY, scale], idx) => {
    const item = { x, y: getShrineHeight(x, z) - 0.14, z, rotY, scale };
    if (idx % 2 === 0) cedarPlacementsA.push(item);
    else cedarPlacementsB.push(item);
  });

  // Mossy boulders around pond shoreline, cliff bases, overlook, and staircase
  const rockPlacements: InstanceTransform[] = [
    [-14.8, 1.8, 0.4, 1.1],
    [-16.2, 6.8, 1.9, 0.95],
    [-23.8, 5.2, 3.2, 1.35],
    [-24.5, -0.5, 0.8, 1.25],
    [-19.2, -3.2, 2.5, 1.45],
    [-15.5, -2.0, 4.1, 0.85],
    [-21.8, 7.6, 5.0, 1.1],
    [-5.2, 23.2, 1.1, 1.2],
    [5.5, 23.4, 2.8, 1.15],
    [-4.8, 39.5, 0.6, 0.9],
    [4.9, 41.2, 3.9, 1.0],
    [-5.0, 59.5, 2.2, 1.1],
    [5.1, 61.0, 4.7, 0.95],
    [-6.5, 76.0, 1.5, 1.3],
    [6.8, 75.8, 3.3, 1.25],
    [12.5, -12.5, 0.9, 1.2],
    [19.5, -12.0, 2.7, 1.4],
    [14.0, -20.0, 4.5, 1.5],
    [-13.5, -11.5, 1.8, 1.35],
    [2.5, -16.5, 3.6, 1.4],
  ].map(([x, z, rotY, scale]) => ({ x, y: getShrineHeight(x, z) - 0.12, z, rotY, scale }));

  // Instanced ground bushes tucking tree bases, stair edges, and pond banks
  const bushPlacements: InstanceTransform[] = [
    [-11.8, 16.2, 0.3, 1.1],
    [11.8, 16.0, 2.1, 1.15],
    [-14.5, 7.5, 1.2, 1.2],
    [-15.2, -1.2, 3.5, 1.05],
    [-23.2, 2.8, 4.4, 1.25],
    [-18.8, 8.2, 0.9, 1.1],
    [-12.2, -4.5, 2.6, 1.0],
    [-9.2, -8.5, 4.1, 1.15],
    [11.5, -6.5, 1.7, 1.2],
    [14.2, -11.5, 3.0, 1.1],
    [18.8, -14.0, 0.5, 1.25],
    [-4.2, 26.5, 1.9, 1.0],
    [4.2, 27.0, 4.2, 1.05],
    [-4.4, 34.5, 0.8, 1.1],
    [4.5, 35.0, 2.9, 1.0],
    [-4.5, 46.5, 3.7, 1.15],
    [4.6, 47.0, 1.4, 1.1],
    [-4.5, 56.0, 5.1, 1.05],
    [4.5, 56.5, 2.2, 1.1],
    [-4.8, 67.0, 0.4, 1.2],
    [4.8, 67.5, 3.3, 1.15],
    [-5.8, 74.5, 1.6, 1.1],
    [5.8, 74.8, 4.8, 1.1],
    [15.5, 7.8, 2.5, 1.2],
    [20.5, 10.5, 0.7, 1.3],
    [25.0, 12.2, 3.9, 1.2],
  ].map(([x, z, rotY, scale]) => ({ x, y: getShrineHeight(x, z) - 0.08, z, rotY, scale }));

  // Approach + staircase stone lanterns (all automatically managed by the 8-lamp LightPool)
  const lanternPlacements: InstanceTransform[] = [
    { x: -3.4, y: 0, z: 7.2 },
    { x: 3.4, y: 0, z: 7.2 },
    { x: -3.4, y: 0, z: 11.4 },
    { x: 3.4, y: 0, z: 11.4 },
    // Staircase landings & stone torii foot lanterns
    { x: -3.0, y: getApproachStairProfileY(40.5), z: 40.5 },
    { x: 3.0, y: getApproachStairProfileY(40.5), z: 40.5 },
    { x: -3.0, y: getApproachStairProfileY(60.5), z: 60.5 },
    { x: 3.0, y: getApproachStairProfileY(60.5), z: 60.5 },
    { x: -3.4, y: getShrineHeight(-3.4, 75.5), z: 75.5 },
    { x: 3.4, y: getShrineHeight(3.4, 75.5), z: 75.5 },
    ...roadLanterns,
  ];

  // All assets merged by material and instanced to keep draw calls minimal for open-world scaling
  await Promise.all([
    mountBatched('./assets/models/hakurei_shrine_hall.glb', [{ x: 0, y: 0, z: 0 }]),
    mountBatched('./assets/models/hakurei_torii.glb', [{ x: 0, y: 0, z: 14.0 }]),
    mountBatched('./assets/models/shrine_storehouse.glb', [{ x: -10.5, y: 0, z: -6.2, rotY: 0.18 }]),
    mountBatched('./assets/models/stone_torii.glb', [{ x: 0, y: getShrineHeight(0, 76.5), z: 76.5 }]),
    mountBatched('./assets/models/stone_lantern_sample.glb', lanternPlacements),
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
    // Batch-3 surrounding props crafted by Que per SHRINE_SURROUNDINGS_SPEC_02.md §7
    mountBatched('./assets/models/jizo_statue.glb', [
      { x: 3.05, y: getShrineHeight(3.05, 46.4), z: 46.4, rotY: -1.45 },
    ]),
    mountBatched('./assets/models/waypost_sign.glb', [
      { x: -4.7, y: getShrineHeight(-4.7, 78.6), z: 78.6, rotY: 1.22 },
    ]),
    mountBatched('./assets/models/stone_stele.glb', [
      { x: 4.6, y: getShrineHeight(4.6, 78.2), z: 78.2, rotY: -0.2 },
    ]),
    mountBatched('./assets/models/pond_bridge.glb', [
      { x: -14.0, y: -1.45, z: 4.3, rotY: 0 },
    ]),
    mountBatched('./assets/models/stone_table_set.glb', [
      { x: 16.5, y: getShrineHeight(16.5, -15.5), z: -15.5, rotY: 0 },
    ]),
    mountBatched('./assets/models/overlook_rail.glb', [
      { x: 16.62, y: getShrineHeight(16.62, -11.15), z: -11.15, rotY: 3.1694 },
      { x: 12.16, y: getShrineHeight(12.16, -15.23), z: -15.23, rotY: 1.6329 },
      { x: 12.5, y: getShrineHeight(12.5, -17.2), z: -17.2, rotY: 1.1689 },
    ]),
    mountBatched('./assets/models/hakurei_sakura_tree.glb', sakuraPlacements),
    mountBatched('./assets/models/hakurei_cedar_tree.glb', cedarPlacementsA),
    mountBatched('./assets/models/cedar_variant_b.glb', cedarPlacementsB),
    mountBatched('./assets/models/moss_rock.glb', rockPlacements),
    mountBatched('./assets/models/shrine_bush.glb', bushPlacements),
  ]);

  lighting.setTimeOfDay(currentHour);
}

void loadHakureiShrine();

// WASD movement + T (1.66m walker) + H (clean film mode)
const keys = new Set<string>();
window.addEventListener('keydown', (e) => {
  const k = e.key.toLowerCase();
  if (k === 't' && !e.repeat) {
    toggleWalkMode();
    return;
  }
  if (k === 'h' && !e.repeat) {
    toggleCleanMode();
    return;
  }
  keys.add(k);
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

  if (walker.isActive()) {
    walker.update(dt, keys, camera);
  } else if (studio.isPovActive() || studio.isPlayingTrack()) {
    studio.update(dt);
  } else {
    studio.update(dt);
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

    controls.update();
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

  const focusPt = walker.isActive() ? walker.getFocusPoint() : controls.target;
  lighting.skyDome.mesh.position.copy(camera.position);
  lighting.skyDome.tick(elapsed);
  lighting.updateShadowFocus(focusPt);
  weather.update(dt, elapsed, camera.position);
  chunkManager.update(focusPt);
  chunkManager.updateLabels(camera);
  lighting.updateLightPool(focusPt);
  surroundings.update(elapsed, lighting.getNightFactor());
  camera.getWorldDirection(forward);
  minimap.update(camera.position, forward);

  if (bloomEnabled) {
    composer.render();
  } else {
    renderer.render(scene, camera);
    sceneDrawCalls = renderer.info.render.calls;
    sceneTriangles = renderer.info.render.triangles;
  }

  // Update real scene telemetry twice per second
  frames++;
  perfAccum += dt;
  if (perfAccum >= 0.5) {
    const fps = Math.round(frames / perfAccum);
    perfFps.textContent = `${fps} FPS`;
    perfCalls.textContent = `${sceneDrawCalls} Calls`;
    perfTris.textContent = `${(sceneTriangles / 1000).toFixed(1)}k Tris`;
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
