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
  50,
  window.innerWidth / window.innerHeight,
  0.1,
  300,
);
camera.position.set(8, 5, 10);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.target.set(0, 1.2, 0);

const materials = new MaterialRegistry();
const lighting = new LightingRig(scene, materials);
const assetLoader = new AssetLoader(materials);

// Calibration stage floor (zero-texture lowpoly ground)
const groundGeo = new THREE.PlaneGeometry(80, 80);
const groundMat = new THREE.MeshStandardMaterial({
  color: 0x4c6844,
  roughness: 0.95,
});
const ground = new THREE.Mesh(groundGeo, groundMat);
ground.rotation.x = -Math.PI / 2;
ground.receiveShadow = true;
scene.add(ground);

const grid = new THREE.GridHelper(40, 40, 0x354730, 0x354730);
grid.position.y = 0.01;
scene.add(grid);

// Load smoke-test Blender prop if exported
assetLoader
  .loadGLB('./assets/models/stone_lantern_sample.glb')
  .then(({ root, lightAnchors }) => {
    scene.add(root);
    for (const pos of lightAnchors) {
      lighting.registerNightLamp(pos);
    }
    lighting.setTimeOfDay(Number(timeSlider.value));
  })
  .catch(() => {
    // Expected before first Blender export
  });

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
document.getElementById('btn-day')?.addEventListener('click', () => updateTime(12.0));
document.getElementById('btn-dusk')?.addEventListener('click', () => updateTime(17.6));
document.getElementById('btn-night')?.addEventListener('click', () => updateTime(21.5));
updateTime(16.5);

// Simple WASD camera panning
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
      move.normalize().multiplyScalar(8 * dt);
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
