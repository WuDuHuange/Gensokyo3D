import * as THREE from 'three';
import type { MaterialRegistry } from './palette';

export class LightingRig {
  readonly sun: THREE.DirectionalLight;
  readonly hemi: THREE.HemisphereLight;
  private readonly scene: THREE.Scene;
  private readonly materials: MaterialRegistry;
  private readonly nightLights: THREE.PointLight[] = [];

  constructor(scene: THREE.Scene, materials: MaterialRegistry) {
    this.scene = scene;
    this.materials = materials;

    this.sun = new THREE.DirectionalLight(0xfff1d6, 2.2);
    this.sun.castShadow = true;
    this.sun.shadow.mapSize.set(2048, 2048);
    this.sun.shadow.camera.near = 1;
    this.sun.shadow.camera.far = 120;
    const d = 35;
    this.sun.shadow.camera.left = -d;
    this.sun.shadow.camera.right = d;
    this.sun.shadow.camera.top = d;
    this.sun.shadow.camera.bottom = -d;
    this.sun.shadow.bias = -0.0005;
    this.scene.add(this.sun);

    this.hemi = new THREE.HemisphereLight(0x9ec5ff, 0x3b4a36, 0.85);
    this.scene.add(this.hemi);

    this.scene.fog = new THREE.FogExp2(0xc7dcf2, 0.008);
    this.scene.background = new THREE.Color(0xc7dcf2);
  }

  registerNightLamp(position: THREE.Vector3, distance = 12, color = 0xffae52): THREE.PointLight {
    const light = new THREE.PointLight(color, 0, distance, 1.8);
    light.position.copy(position);
    this.scene.add(light);
    this.nightLights.push(light);
    return light;
  }

  setTimeOfDay(hour: number): void {
    const clamped = ((hour % 24) + 24) % 24;
    const sunAngle = ((clamped - 6) / 12) * Math.PI;
    const elevation = Math.sin(sunAngle);
    const azimuth = Math.cos(sunAngle);

    this.sun.position.set(azimuth * 45, Math.max(elevation, -0.2) * 45, 22);

    const dayFactor = THREE.MathUtils.smoothstep(elevation, -0.08, 0.25);
    const duskFactor = Math.max(0, 1 - Math.abs(elevation - 0.06) / 0.22);
    const nightFactor = 1 - dayFactor;

    const skyDay = new THREE.Color(0x9bc4ec);
    const skyDusk = new THREE.Color(0xe07b53);
    const skyNight = new THREE.Color(0x131b2e);

    const skyColor = skyNight
      .clone()
      .lerp(skyDay, dayFactor)
      .lerp(skyDusk, duskFactor * 0.65);

    this.scene.background = skyColor;
    if (this.scene.fog instanceof THREE.FogExp2) {
      this.scene.fog.color.copy(skyColor);
    }

    this.sun.intensity = Math.max(0.05, dayFactor * 2.4);
    this.sun.color.setHex(0xfff4e0).lerp(new THREE.Color(0xff8c4a), duskFactor * 0.75);

    this.hemi.intensity = 0.28 + dayFactor * 0.65;
    this.hemi.color.copy(skyColor);

    this.materials.setNightGlowFactor(nightFactor);
    const lampIntensity = nightFactor * 14;
    for (const lamp of this.nightLights) {
      lamp.intensity = lampIntensity;
    }
  }
}
