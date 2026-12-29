import * as THREE from 'three';
import type { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { TransformControls } from 'three/examples/jsm/controls/TransformControls.js';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { getApproachStairProfileY, getShrineHeight } from '../core/terrain';

export interface StageActor {
  id: string;
  name: string;
  root: THREE.Group;
  mixer?: THREE.AnimationMixer;
  eyeHeight: number;
}

export interface CameraKeyframe {
  pos: THREE.Vector3;
  target: THREE.Vector3;
  fov: number;
}

function groundAt(x: number, z: number): number {
  if (Math.abs(x) <= 2.2 && z >= 21.5 && z <= 75.0) {
    return getApproachStairProfileY(z);
  }
  return getShrineHeight(x, z);
}

/**
 * Lightweight, collapsible Stage Director studio for Gensokyo 3D:
 * - Local drag-and-drop / file-picker GLB/GLTF actor import (zero copyright risk)
 * - Built-in stylized shrine-maiden mannequin actor for immediate staging tests
 * - TransformControls gizmo (move/rotate, auto-grounding)
 * - Photographer camera keyframes playback, FOV lens control, and Actor POV mode
 */
export class StageDirector {
  readonly actors: StageActor[] = [];
  readonly keyframes: CameraKeyframe[] = [];

  private readonly loader = new GLTFLoader();
  private readonly gizmo: TransformControls;
  private selectedActor: StageActor | null = null;
  private povActive = false;
  private playingTrack = false;
  private trackProgress = 0;
  private actorCounter = 1;
  private onStateChange?: () => void;

  constructor(
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.PerspectiveCamera,
    private readonly controls: OrbitControls,
    domElement: HTMLElement,
  ) {
    this.gizmo = new TransformControls(camera, domElement);
    this.gizmo.setSize(0.75);
    this.gizmo.addEventListener('dragging-changed', (e) => {
      this.controls.enabled = !e.value;
    });
    this.gizmo.addEventListener('objectChange', () => {
      if (this.selectedActor && this.gizmo.getMode() === 'translate') {
        const p = this.selectedActor.root.position;
        p.y = groundAt(p.x, p.z);
      }
    });
    const gizmoHelper = this.gizmo.getHelper();
    gizmoHelper.visible = false;
    this.scene.add(gizmoHelper);
  }

  setStateListener(cb: () => void): void {
    this.onStateChange = cb;
  }

  isPovActive(): boolean {
    return this.povActive;
  }

  isPlayingTrack(): boolean {
    return this.playingTrack;
  }

  setGizmoVisible(visible: boolean): void {
    this.gizmo.getHelper().visible = visible && this.selectedActor !== null;
    this.gizmo.enabled = visible && this.selectedActor !== null;
  }

  setGizmoMode(mode: 'translate' | 'rotate'): void {
    this.gizmo.setMode(mode);
  }

  selectActor(actor: StageActor | null, showGizmo = true): void {
    this.selectedActor = actor;
    if (actor) {
      this.gizmo.attach(actor.root);
      this.setGizmoVisible(showGizmo);
    } else {
      this.gizmo.detach();
      this.setGizmoVisible(false);
      this.povActive = false;
    }
    this.onStateChange?.();
  }

  /** Spawns a compliant stylized 1.60m red-white shrine mannequin for staging tests. */
  spawnTestActor(x = 0, z = 6.2): StageActor {
    const group = new THREE.Group();
    const whiteMat = new THREE.MeshToonMaterial({ color: 0xf8f4ee });
    const redMat = new THREE.MeshToonMaterial({ color: 0xd6362c });
    const skinMat = new THREE.MeshToonMaterial({ color: 0xffdfd0 });
    const hairMat = new THREE.MeshToonMaterial({ color: 0x3b2a26 });

    // Hakama skirt
    const skirt = new THREE.Mesh(new THREE.ConeGeometry(0.32, 0.78, 12), redMat);
    skirt.position.y = 0.44;
    skirt.castShadow = true;
    group.add(skirt);

    // Upper torso (white kosode)
    const torso = new THREE.Mesh(new THREE.CylinderGeometry(0.14, 0.17, 0.46, 10), whiteMat);
    torso.position.y = 0.98;
    torso.castShadow = true;
    group.add(torso);

    // Detached red-white sleeves
    for (const sign of [-1, 1]) {
      const sleeve = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.36, 8), whiteMat);
      sleeve.position.set(sign * 0.24, 0.94, 0);
      sleeve.rotation.z = sign * 0.35;
      sleeve.castShadow = true;
      group.add(sleeve);
    }

    // Head & hair bob
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.145, 14, 12), skinMat);
    head.position.y = 1.36;
    head.castShadow = true;
    group.add(head);

    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.156, 14, 12, 0, Math.PI * 2, 0, Math.PI * 0.68), hairMat);
    hair.position.set(0, 1.38, -0.02);
    hair.castShadow = true;
    group.add(hair);

    // Iconic red ribbon bow on back of head
    for (const sign of [-1, 1]) {
      const bow = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.08, 0.04), redMat);
      bow.position.set(sign * 0.11, 1.44, -0.13);
      bow.rotation.z = sign * -0.25;
      group.add(bow);
    }

    const offsetX = x + ((this.actorCounter - 1) % 3 - 1) * 1.1;
    group.position.set(offsetX, groundAt(offsetX, z), z);
    this.scene.add(group);

    const actor: StageActor = {
      id: `actor_${this.actorCounter}`,
      name: `测试演员 #${this.actorCounter}`,
      root: group,
      eyeHeight: 1.42,
    };
    this.actorCounter++;
    this.actors.push(actor);
    this.selectActor(actor, true);
    return actor;
  }

  /** Imports a local .glb / .gltf character model via browser memory URL. */
  async importLocalModel(file: File): Promise<StageActor> {
    const url = URL.createObjectURL(file);
    try {
      const gltf = await this.loader.loadAsync(url);
      const wrapper = new THREE.Group();
      const model = gltf.scene;

      // Auto-ground and normalize height if overly huge/tiny
      model.updateMatrixWorld(true);
      const box = new THREE.Box3().setFromObject(model);
      const size = new THREE.Vector3();
      const center = new THREE.Vector3();
      box.getSize(size);
      box.getCenter(center);

      const scale = size.y > 0.01 && (size.y > 4.0 || size.y < 0.4) ? 1.62 / size.y : 1.0;
      model.scale.setScalar(scale);
      model.position.set(-center.x * scale, -box.min.y * scale, -center.z * scale);
      model.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.castShadow = true;
          obj.receiveShadow = true;
        }
      });
      wrapper.add(model);

      const spawnX = this.controls.target.x;
      const spawnZ = this.controls.target.z;
      wrapper.position.set(spawnX, groundAt(spawnX, spawnZ), spawnZ);
      this.scene.add(wrapper);

      let mixer: THREE.AnimationMixer | undefined;
      if (gltf.animations.length > 0) {
        mixer = new THREE.AnimationMixer(model);
        mixer.clipAction(gltf.animations[0]).play();
      }

      const actor: StageActor = {
        id: `actor_${this.actorCounter++}`,
        name: file.name.replace(/\.(glb|gltf)$/i, ''),
        root: wrapper,
        mixer,
        eyeHeight: Math.max(1.2, Math.min(1.85, size.y * scale * 0.88)),
      };
      this.actors.push(actor);
      this.selectActor(actor, true);
      return actor;
    } finally {
      URL.revokeObjectURL(url);
    }
  }

  clearActors(): void {
    this.selectActor(null, false);
    for (const a of this.actors) {
      this.scene.remove(a.root);
    }
    this.actors.length = 0;
    this.onStateChange?.();
  }

  toggleActorPov(): boolean {
    if (!this.selectedActor) return false;
    this.povActive = !this.povActive;
    if (this.povActive) {
      this.playingTrack = false;
      this.setGizmoVisible(false);
    } else {
      this.setGizmoVisible(true);
    }
    this.onStateChange?.();
    return this.povActive;
  }

  addKeyframe(): void {
    this.keyframes.push({
      pos: this.camera.position.clone(),
      target: this.controls.target.clone(),
      fov: this.camera.fov,
    });
    this.onStateChange?.();
  }

  clearKeyframes(): void {
    this.keyframes.length = 0;
    this.playingTrack = false;
    this.onStateChange?.();
  }

  togglePlayTrack(): boolean {
    if (this.keyframes.length < 2) return false;
    this.playingTrack = !this.playingTrack;
    if (this.playingTrack) {
      this.povActive = false;
      this.trackProgress = 0;
      this.setGizmoVisible(false);
    }
    this.onStateChange?.();
    return this.playingTrack;
  }

  update(dt: number): void {
    for (const actor of this.actors) {
      actor.mixer?.update(dt);
    }

    if (this.povActive && this.selectedActor) {
      const root = this.selectedActor.root;
      const forward = new THREE.Vector3(0, 0, 1).applyQuaternion(root.quaternion).normalize();
      const eyePos = root.position
        .clone()
        .add(new THREE.Vector3(0, this.selectedActor.eyeHeight, 0))
        .addScaledVector(forward, 0.22);
      const lookPos = eyePos.clone().addScaledVector(forward, 6.0);
      this.camera.position.lerp(eyePos, 1 - Math.exp(-10 * dt));
      this.camera.lookAt(lookPos);
      return;
    }

    if (this.playingTrack && this.keyframes.length >= 2) {
      const totalSegments = this.keyframes.length - 1;
      const durationSec = totalSegments * 3.2;
      this.trackProgress += dt / durationSec;
      if (this.trackProgress >= 1.0) {
        this.trackProgress = 1.0;
        this.playingTrack = false;
        this.onStateChange?.();
      }

      const posCurve = new THREE.CatmullRomCurve3(this.keyframes.map((k) => k.pos));
      const targetCurve = new THREE.CatmullRomCurve3(this.keyframes.map((k) => k.target));
      this.camera.position.copy(posCurve.getPoint(this.trackProgress));
      this.controls.target.copy(targetCurve.getPoint(this.trackProgress));

      const fIdx = this.trackProgress * totalSegments;
      const i0 = Math.min(Math.floor(fIdx), totalSegments - 1);
      const frac = fIdx - i0;
      this.camera.fov = THREE.MathUtils.lerp(this.keyframes[i0].fov, this.keyframes[i0 + 1].fov, frac);
      this.camera.updateProjectionMatrix();
    }
  }
}
