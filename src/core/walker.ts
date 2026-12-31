import * as THREE from 'three';
import { getApproachStairProfileY, getShrineHeight, VILLAGE_OFFSET_X } from './terrain';

const EYE_HEIGHT = 1.66;
const WALK_SPEED = 3.2;
const RUN_SPEED = 6.8;
const GRAVITY = 18.0;
const JUMP_SPEED = 6.5;

/**
 * First-person 1.66m ground walker (T key toggle) matching Chaotic-Pendulum's
 * real-scale immersion: walks step-by-step up the 60m mountain staircase.
 */
export class FirstPersonWalker {
  private active = false;
  private readonly position = new THREE.Vector3(0, 0, 18.5);
  private yaw = Math.PI; // looking toward -Z (main hall)
  private pitch = 0.04;
  private velY = 0;
  private grounded = true;
  private bobPhase = 0;
  private dragging = false;
  private lastMouseX = 0;
  private lastMouseY = 0;

  constructor(domElement: HTMLElement) {
    domElement.addEventListener('pointerdown', (e) => {
      if (!this.active) return;
      this.dragging = true;
      this.lastMouseX = e.clientX;
      this.lastMouseY = e.clientY;
    });
    window.addEventListener('pointermove', (e) => {
      if (!this.active || !this.dragging) return;
      const dx = e.clientX - this.lastMouseX;
      const dy = e.clientY - this.lastMouseY;
      this.lastMouseX = e.clientX;
      this.lastMouseY = e.clientY;
      this.yaw -= dx * 0.0045;
      this.pitch = THREE.MathUtils.clamp(this.pitch - dy * 0.0038, -1.15, 1.15);
    });
    window.addEventListener('pointerup', () => {
      this.dragging = false;
    });
  }

  isActive(): boolean {
    return this.active;
  }

  getGroundY(x: number, z: number): number {
    // Use exact analytical stair profile when walking on the 60m stone staircase
    if (Math.abs(x) <= 2.2 && z >= 21.5 && z <= 75.0) {
      return getApproachStairProfileY(z);
    }
    // Walk cleanly across the Village East Gate stone bridge over the moat canal
    if (Math.abs(x - VILLAGE_OFFSET_X) <= 3.3 && z >= 353.0 && z <= 365.0) {
      return -17.77;
    }
    return getShrineHeight(x, z);
  }

  enterFromCamera(camera: THREE.PerspectiveCamera, lookTarget: THREE.Vector3): void {
    this.active = true;
    const x = THREE.MathUtils.clamp(camera.position.x, -180, 300);
    const z = THREE.MathUtils.clamp(camera.position.z, -100, 480);
    const groundY = this.getGroundY(x, z);
    this.position.set(x, groundY, z);
    const dir = lookTarget.clone().sub(camera.position);
    this.yaw = Math.atan2(-dir.x, -dir.z);
    this.pitch = THREE.MathUtils.clamp(Math.atan2(dir.y, Math.hypot(dir.x, dir.z)), -0.6, 0.6);
    this.velY = 0;
    this.grounded = true;
  }

  exit(): void {
    this.active = false;
    this.dragging = false;
  }

  getFocusPoint(out = new THREE.Vector3()): THREE.Vector3 {
    return out.copy(this.position).add(new THREE.Vector3(0, EYE_HEIGHT, 0));
  }

  update(dt: number, keys: Set<string>, camera: THREE.PerspectiveCamera): void {
    if (!this.active) return;

    const forward = new THREE.Vector3(-Math.sin(this.yaw), 0, -Math.cos(this.yaw));
    const right = new THREE.Vector3(Math.cos(this.yaw), 0, -Math.sin(this.yaw));
    const move = new THREE.Vector3();

    if (keys.has('w')) move.add(forward);
    if (keys.has('s')) move.sub(forward);
    if (keys.has('d')) move.add(right);
    if (keys.has('a')) move.sub(right);

    const speed = keys.has('shift') ? RUN_SPEED : WALK_SPEED;
    const isMoving = move.lengthSq() > 0;
    if (isMoving) {
      move.normalize().multiplyScalar(speed * dt);
      this.position.x = THREE.MathUtils.clamp(this.position.x + move.x, -190, 310);
      this.position.z = THREE.MathUtils.clamp(this.position.z + move.z, -105, 490);
      this.bobPhase += dt * (keys.has('shift') ? 13 : 9);
    }

    if (keys.has(' ') && this.grounded) {
      this.velY = JUMP_SPEED;
      this.grounded = false;
    }

    const groundY = this.getGroundY(this.position.x, this.position.z);
    if (!this.grounded || this.position.y > groundY + 0.05) {
      this.velY -= GRAVITY * dt;
      this.position.y += this.velY * dt;
      if (this.position.y <= groundY) {
        this.position.y = groundY;
        this.velY = 0;
        this.grounded = true;
      }
    } else {
      // Smooth step climbing along stairs & slopes
      this.position.y = THREE.MathUtils.lerp(this.position.y, groundY, Math.min(1, dt * 16));
      this.grounded = true;
    }

    const bobOffset = isMoving && this.grounded ? Math.sin(this.bobPhase) * 0.045 : 0;
    camera.position.set(this.position.x, this.position.y + EYE_HEIGHT + bobOffset, this.position.z);
    camera.rotation.order = 'YXZ';
    camera.rotation.y = this.yaw;
    camera.rotation.x = this.pitch;
    camera.rotation.z = 0;
  }
}
