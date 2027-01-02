import * as THREE from 'three';
import type { MaterialRegistry } from './palette';
import { AnimeSkyDome } from './sky';

interface LampAnchor {
  name: string;
  position: THREE.Vector3;
  distance: number;
  color: number;
  priority: number;
}

const MAX_ACTIVE_POINT_LIGHTS = 8;

export class LightingRig {
  readonly sun: THREE.DirectionalLight;
  readonly hemi: THREE.HemisphereLight;
  readonly skyDome: AnimeSkyDome;

  private readonly scene: THREE.Scene;
  private readonly materials: MaterialRegistry;
  private readonly anchors: LampAnchor[] = [];
  private readonly lightPool: THREE.PointLight[] = [];
  private nightFactor = 0;

  constructor(scene: THREE.Scene, materials: MaterialRegistry) {
    this.scene = scene;
    this.materials = materials;

    this.skyDome = new AnimeSkyDome();
    this.scene.add(this.skyDome.mesh);

    this.sun = new THREE.DirectionalLight(0xfff1d6, 2.2);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 1;
    this.sun.shadow.camera.far = 110;
    const d = 32;
    this.sun.shadow.camera.left = -d;
    this.sun.shadow.camera.right = d;
    this.sun.shadow.camera.top = d;
    this.sun.shadow.camera.bottom = -d;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);

    this.hemi = new THREE.HemisphereLight(0xaad0ff, 0x455847, 0.9);
    this.scene.add(this.hemi);

    // Gentle atmospheric haze density so distant mountains & landmarks stay crisp instead of whiteout
    this.scene.fog = new THREE.FogExp2(0x9ec6eb, 0.0015);

    // Pre-allocate fixed PointLight pool so large maps never trigger WebGL shader recompiles
    for (let i = 0; i < MAX_ACTIVE_POINT_LIGHTS; i++) {
      const pt = new THREE.PointLight(0xffb259, 0, 12, 1.75);
      pt.visible = false;
      this.scene.add(pt);
      this.lightPool.push(pt);
    }
  }

  registerNightLamp(
    position: THREE.Vector3,
    name = 'LIGHT_GENERIC',
    distance?: number,
    color = 0xffb259,
  ): void {
    const isHighPriority =
      name.startsWith('LIGHT_ANDON') ||
      name.startsWith('LIGHT_STALL') ||
      name.startsWith('LIGHT_IZAKAYA') ||
      name.startsWith('LIGHT_BELLTOWER') ||
      name.startsWith('LIGHT_SDM_') ||
      name.startsWith('LIGHT_PIER');
    this.anchors.push({
      name,
      position: position.clone(),
      distance: distance ?? (isHighPriority ? 15 : 12),
      color,
      priority: isHighPriority ? 2 : 1,
    });
  }

  getActiveLampCount(): number {
    if (this.nightFactor <= 0.02) return 0;
    return Math.min(this.anchors.length, MAX_ACTIVE_POINT_LIGHTS);
  }

  getTotalAnchorCount(): number {
    return this.anchors.length;
  }

  getNightFactor(): number {
    return this.nightFactor;
  }

  /** Assigns the fixed PointLight pool to the nearest night anchors around focusPoint. */
  updateLightPool(focusPoint: THREE.Vector3): void {
    const lampIntensity = this.nightFactor * 14.5;
    if (lampIntensity <= 0.05 || this.anchors.length === 0) {
      for (const light of this.lightPool) {
        light.visible = false;
        light.intensity = 0;
      }
      return;
    }

    const sorted = this.anchors
      .map((anchor) => {
        const dist = anchor.position.distanceTo(focusPoint);
        // Priority lamps (street andon, stalls, izakaya, belltower) receive a distance bonus inside 32m
        const score = dist - (anchor.priority > 1 && dist < 32 ? 9.0 : 0);
        return { anchor, score };
      })
      .sort((a, b) => a.score - b.score);

    for (let i = 0; i < this.lightPool.length; i++) {
      const light = this.lightPool[i];
      const entry = sorted[i];
      if (!entry) {
        light.visible = false;
        light.intensity = 0;
        continue;
      }
      light.visible = true;
      light.position.copy(entry.anchor.position);
      light.distance = entry.anchor.distance;
      light.color.setHex(entry.anchor.color);
      light.intensity = lampIntensity;
    }
  }

  setTimeOfDay(hour: number): void {
    const clamped = ((hour % 24) + 24) % 24;
    const sunAngle = ((clamped - 6) / 12) * Math.PI;
    const elevation = Math.sin(sunAngle);
    const azimuth = Math.cos(sunAngle);

    const sunDir = new THREE.Vector3(azimuth, Math.max(elevation, -0.15), 0.48).normalize();
    this.sun.position.copy(sunDir).multiplyScalar(48);

    const dayFactor = THREE.MathUtils.smoothstep(elevation, -0.08, 0.25);
    const duskFactor = Math.max(0, 1 - Math.abs(elevation - 0.06) / 0.24);
    this.nightFactor = 1 - dayFactor;

    // Stylized anime sky palette (warm sunlit zenith, rosy-amber dusk, indigo night)
    const zenithDay = new THREE.Color(0x3f84e5);
    const zenithDusk = new THREE.Color(0x52457a);
    const zenithNight = new THREE.Color(0x0d152a);

    const horizonDay = new THREE.Color(0x9ec6eb);
    const horizonDusk = new THREE.Color(0xe88b68);
    const horizonNight = new THREE.Color(0x182542);

    const zenith = zenithNight
      .clone()
      .lerp(zenithDay, dayFactor)
      .lerp(zenithDusk, duskFactor * 0.75);
    const horizon = horizonNight
      .clone()
      .lerp(horizonDay, dayFactor)
      .lerp(horizonDusk, duskFactor * 0.82);

    const sunCol = new THREE.Color(0xfff5df).lerp(new THREE.Color(0xff8a47), duskFactor * 0.8);
    const moonDir = new THREE.Vector3(-azimuth, Math.max(-elevation, 0.25), -0.45).normalize();
    const celestialDir = this.nightFactor > 0.6 ? moonDir : sunDir;
    const celestialColor = this.nightFactor > 0.6 ? new THREE.Color(0xcbdcff) : sunCol;

    this.skyDome.update(zenith, horizon, celestialDir, celestialColor, this.nightFactor);

    if (this.scene.fog instanceof THREE.FogExp2) {
      this.scene.fog.color.copy(horizon);
      // Keep distance visibility crisp across 450m–700m open-world spans
      this.scene.fog.density = 0.00125 + duskFactor * 0.00055 + this.nightFactor * 0.00075;
    }

    this.sun.intensity = Math.max(0.18, dayFactor * 2.25);
    this.sun.color.copy(this.nightFactor > 0.65 ? new THREE.Color(0x88a8e6) : sunCol);

    // Cool violet/blue anime shadow fill via HemisphereLight
    const shadowGroundDay = new THREE.Color(0x506954);
    const shadowGroundDusk = new THREE.Color(0x584266);
    const shadowGroundNight = new THREE.Color(0x1b2238);
    const groundFill = shadowGroundNight
      .clone()
      .lerp(shadowGroundDay, dayFactor)
      .lerp(shadowGroundDusk, duskFactor * 0.7);

    this.hemi.intensity = 0.42 + dayFactor * 0.62;
    this.hemi.color.copy(horizon);
    this.hemi.groundColor.copy(groundFill);

    this.materials.setNightGlowFactor(this.nightFactor);
    this.materials.setRimLight(celestialColor, 0.35 + dayFactor * 0.65 + duskFactor * 0.4);
  }
}
