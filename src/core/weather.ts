import * as THREE from 'three';

export type WeatherMode = 'clear' | 'misty' | 'rain' | 'snow' | 'scarlet';

export interface WeatherAtmosphere {
  fogDensityScale: number;
  cloudCoverage: number;
  sunIntensityScale: number;
  tintColor: THREE.Color | null;
  tintWeight: number;
}

const WEATHER_PRESETS: Record<WeatherMode, WeatherAtmosphere> = {
  clear: {
    fogDensityScale: 1.0,
    cloudCoverage: 0.42,
    sunIntensityScale: 1.0,
    tintColor: null,
    tintWeight: 0.0,
  },
  misty: {
    fogDensityScale: 2.35,
    cloudCoverage: 0.68,
    sunIntensityScale: 0.78,
    tintColor: new THREE.Color(0xc2d8e8),
    tintWeight: 0.35,
  },
  rain: {
    fogDensityScale: 1.9,
    cloudCoverage: 0.88,
    sunIntensityScale: 0.52,
    tintColor: new THREE.Color(0x5b6c82),
    tintWeight: 0.55,
  },
  snow: {
    fogDensityScale: 1.7,
    cloudCoverage: 0.76,
    sunIntensityScale: 0.72,
    tintColor: new THREE.Color(0xd2e4f5),
    tintWeight: 0.42,
  },
  // Touhou 6 EoSD signature Scarlet Mist Incident!
  scarlet: {
    fogDensityScale: 2.15,
    cloudCoverage: 0.78,
    sunIntensityScale: 0.75,
    tintColor: new THREE.Color(0xb82934),
    tintWeight: 0.68,
  },
};

function createSoftDotTexture(colorHex: string): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 32;
  c.height = 32;
  const ctx = c.getContext('2d')!;
  const grad = ctx.createRadialGradient(16, 16, 2, 16, 16, 15);
  grad.addColorStop(0, colorHex);
  grad.addColorStop(1, 'rgba(255,255,255,0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 32, 32);
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Lightweight 5-mode dynamic weather controller (Clear / Misty / Rain / Snow / Scarlet Mist).
 * Particles stay centered around the camera so weather works seamlessly across the entire open world.
 */
export class WeatherSystem {
  private mode: WeatherMode = 'clear';
  private readonly rainPoints: THREE.Points;
  private readonly rainPositions: Float32Array;
  private readonly snowPoints: THREE.Points;
  private readonly snowPositions: Float32Array;
  private readonly count = 700;

  constructor(scene: THREE.Scene) {
    // Rain streaks
    this.rainPositions = new Float32Array(this.count * 3);
    for (let i = 0; i < this.count; i++) {
      this.rainPositions[i * 3] = (Math.random() - 0.5) * 60;
      this.rainPositions[i * 3 + 1] = Math.random() * 28;
      this.rainPositions[i * 3 + 2] = (Math.random() - 0.5) * 60;
    }
    const rainGeo = new THREE.BufferGeometry();
    rainGeo.setAttribute('position', new THREE.BufferAttribute(this.rainPositions, 3));
    const rainMat = new THREE.PointsMaterial({
      color: 0xc8e0ff,
      size: 0.22,
      transparent: true,
      opacity: 0.65,
      depthWrite: false,
    });
    this.rainPoints = new THREE.Points(rainGeo, rainMat);
    this.rainPoints.visible = false;
    this.rainPoints.frustumCulled = false;
    scene.add(this.rainPoints);

    // Snowflakes
    this.snowPositions = new Float32Array(this.count * 3);
    for (let i = 0; i < this.count; i++) {
      this.snowPositions[i * 3] = (Math.random() - 0.5) * 64;
      this.snowPositions[i * 3 + 1] = Math.random() * 26;
      this.snowPositions[i * 3 + 2] = (Math.random() - 0.5) * 64;
    }
    const snowGeo = new THREE.BufferGeometry();
    snowGeo.setAttribute('position', new THREE.BufferAttribute(this.snowPositions, 3));
    const snowMat = new THREE.PointsMaterial({
      map: createSoftDotTexture('#ffffff'),
      size: 0.34,
      transparent: true,
      alphaTest: 0.05,
      opacity: 0.9,
      depthWrite: false,
    });
    this.snowPoints = new THREE.Points(snowGeo, snowMat);
    this.snowPoints.visible = false;
    this.snowPoints.frustumCulled = false;
    scene.add(this.snowPoints);
  }

  getMode(): WeatherMode {
    return this.mode;
  }

  getAtmosphere(): WeatherAtmosphere {
    return WEATHER_PRESETS[this.mode];
  }

  setMode(mode: WeatherMode): void {
    this.mode = mode;
    this.rainPoints.visible = mode === 'rain';
    this.snowPoints.visible = mode === 'snow';
  }

  update(dt: number, elapsed: number, centerPos: THREE.Vector3): void {
    if (this.mode === 'rain') {
      this.rainPoints.position.set(centerPos.x, centerPos.y - 6, centerPos.z);
      const attr = this.rainPoints.geometry.attributes.position as THREE.BufferAttribute;
      for (let i = 0; i < this.count; i++) {
        let y = attr.getY(i) - 24.0 * dt;
        let x = attr.getX(i) + 2.2 * dt;
        if (y < -4) y = 26;
        if (x > 30) x = -30;
        attr.setXY(i, x, y);
      }
      attr.needsUpdate = true;
    } else if (this.mode === 'snow') {
      this.snowPoints.position.set(centerPos.x, centerPos.y - 6, centerPos.z);
      const attr = this.snowPoints.geometry.attributes.position as THREE.BufferAttribute;
      for (let i = 0; i < this.count; i++) {
        let y = attr.getY(i) - 2.6 * dt;
        let x = attr.getX(i) + Math.sin(elapsed * 0.9 + i) * 0.8 * dt;
        if (y < -4) y = 24;
        if (x > 32) x = -32;
        if (x < -32) x = 32;
        attr.setXY(i, x, y);
      }
      attr.needsUpdate = true;
    }
  }
}
