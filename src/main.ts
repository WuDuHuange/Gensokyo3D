import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { AssetLoader } from './core/assets';
import { LightingRig } from './core/lighting';
import { MaterialRegistry } from './core/palette';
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
  300,
);
camera.position.set(14, 7.5, 22);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.49;
controls.target.set(0, 2.8, 3.0);

const materials = new MaterialRegistry();
const lighting = new LightingRig(scene, materials);
const assetLoader = new AssetLoader(materials);

// Precinct grass ground & flagstone approach path
const groundGeo = new THREE.PlaneGeometry(120, 120);
const groundMat = new THREE.MeshStandardMaterial({
  color: 0x4b6842,
  roughness: 0.95,
});
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

const flagstoneMat = materials.get('MAT_STONE_LIGHT')!;
for (let i = 0; i < 16; i++) {
  const slab = new THREE.Mesh(
    new THREE.BoxGeometry(3.2, 0.08, 1.05),
    flagstoneMat,
  );
  slab.position.set(0, 0.04, 5.2 + i * 1.18);
  slab.receiveShadow = true;
  scene.add(slab);
}

// HUD bindings
const timeSlider = document.getElementById('time-slider') as HTMLInputElement;
const timeLabel = document.getElementById('time-label')!;

function updateTime(hour: number): void {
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

async function loadHakureiShrine(): Promise<void> {
  const mount = async (
    url: string,
    pos: [number, number, number],
    rotY = 0,
  ): Promise<void> => {
    const { root, lightAnchors } = await assetLoader.loadGLB(url);
    root.position.set(pos[0], pos[1], pos[2]);
    root.rotation.y = rotY;
    root.updateMatrixWorld(true);
    scene.add(root);

    const worldPos = new THREE.Vector3();
    for (const localAnchor of lightAnchors) {
      worldPos.copy(localAnchor).applyMatrix4(root.matrixWorld);
      lighting.registerNightLamp(worldPos.clone());
    }
  };

  await Promise.all([
    // Main Irimoya Shrine Hall at origin (facing +Z in Three.js)
    mount('./assets/models/hakurei_shrine_hall.glb', [0, 0, 0]),
    // Grand Vermilion Myojin Torii along the approach
    mount('./assets/models/hakurei_torii.glb', [0, 0, 14.0]),
    // Four stone lanterns lining the approach with automatic night lamps
    mount('./assets/models/stone_lantern_sample.glb', [-3.4, 0, 7.2]),
    mount('./assets/models/stone_lantern_sample.glb', [3.4, 0, 7.2]),
    mount('./assets/models/stone_lantern_sample.glb', [-3.4, 0, 11.4]),
    mount('./assets/models/stone_lantern_sample.glb', [3.4, 0, 11.4]),
  ]);

  lighting.setTimeOfDay(Number(timeSlider.value));
}

void loadHakureiShrine();

// WASD camera movement
const keys = new Set<string>();
window.addEventListener('keydown', (e) => keys.add(e.key.toLowerCase()));
window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));

const clock = new THREE.Clock();
const forward = new THREE.Vector3();
const right = new THREE.Vector3();
const move = new THREE.Vector3();

function animate(): void {
  requestAnimationFrame(animate);
  const dt = Math.min(clock.getDelta(), 0.1);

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
  renderer.render(scene, camera);
}
animate();

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
});
