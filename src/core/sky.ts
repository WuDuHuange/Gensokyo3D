import * as THREE from 'three';

/**
 * Makoto Shinkai / Ghibli-inspired Anime Sky Dome with:
 * - Atmospheric zenith-to-horizon Rayleigh gradient
 * - Drifting procedural stylized FBM cumulus clouds with sun silver-lining & cool undersides
 * - Glowing Sun / crisp Full Moon disc + night starfield
 */
export class AnimeSkyDome {
  readonly mesh: THREE.Mesh;
  private readonly uniforms: {
    uZenithColor: { value: THREE.Color };
    uHorizonColor: { value: THREE.Color };
    uGroundColor: { value: THREE.Color };
    uSunDir: { value: THREE.Vector3 };
    uSunColor: { value: THREE.Color };
    uCloudColor: { value: THREE.Color };
    uCloudShadowColor: { value: THREE.Color };
    uCloudCoverage: { value: number };
    uNightFactor: { value: number };
    uTime: { value: number };
  };

  constructor() {
    this.uniforms = {
      uZenithColor: { value: new THREE.Color(0x3a7fe0) },
      uHorizonColor: { value: new THREE.Color(0x9ec6eb) },
      uGroundColor: { value: new THREE.Color(0x526b6e) },
      uSunDir: { value: new THREE.Vector3(0.4, 0.6, 0.5).normalize() },
      uSunColor: { value: new THREE.Color(0xfff4d4) },
      uCloudColor: { value: new THREE.Color(0xffffff) },
      uCloudShadowColor: { value: new THREE.Color(0x88a4c8) },
      uCloudCoverage: { value: 0.42 },
      uNightFactor: { value: 0.0 },
      uTime: { value: 0.0 },
    };

    const geo = new THREE.SphereGeometry(1280, 32, 20);
    const mat = new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: this.uniforms,
      vertexShader: /* glsl */ `
        varying vec3 vWorldDir;
        void main() {
          vec4 worldPos = modelMatrix * vec4(position, 1.0);
          vWorldDir = normalize(position);
          gl_Position = projectionMatrix * viewMatrix * worldPos;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform vec3 uZenithColor;
        uniform vec3 uHorizonColor;
        uniform vec3 uGroundColor;
        uniform vec3 uSunDir;
        uniform vec3 uSunColor;
        uniform vec3 uCloudColor;
        uniform vec3 uCloudShadowColor;
        uniform float uCloudCoverage;
        uniform float uNightFactor;
        uniform float uTime;
        varying vec3 vWorldDir;

        float hash21(vec2 p) {
          p = fract(p * vec2(123.34, 456.21));
          p += dot(p, p + 45.32);
          return fract(p.x * p.y);
        }

        float noise2(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          float a = hash21(i);
          float b = hash21(i + vec2(1.0, 0.0));
          float c = hash21(i + vec2(0.0, 1.0));
          float d = hash21(i + vec2(1.0, 1.0));
          return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
        }

        float fbm(vec2 p) {
          float v = 0.0;
          float amp = 0.52;
          for (int i = 0; i < 4; i++) {
            v += amp * noise2(p);
            p = p * 2.06 + vec2(17.1, 31.7);
            amp *= 0.5;
          }
          return v;
        }

        float hash31(vec3 p) {
          p = fract(p * 0.3183099 + 0.1);
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        void main() {
          vec3 dir = normalize(vWorldDir);
          float h = dir.y;

          vec3 col;
          if (h >= 0.0) {
            float t = pow(clamp(h, 0.0, 1.0), 0.52);
            col = mix(uHorizonColor, uZenithColor, t);
          } else {
            float t = pow(clamp(-h, 0.0, 1.0), 0.45);
            col = mix(uHorizonColor, uGroundColor, t);
          }

          // Sun / Full Moon disc + warm atmospheric scattering halo
          vec3 sunN = normalize(uSunDir);
          float sunDot = max(dot(dir, sunN), 0.0);
          float halo = pow(sunDot, 10.0) * 0.35;
          float disc = smoothstep(0.9968, 0.9988, sunDot) * 1.45;
          col += uSunColor * (halo + disc);

          // Crisp anime starfield at night (above horizon)
          if (uNightFactor > 0.05 && h > 0.06) {
            vec3 starCell = floor(dir * 185.0);
            float n = hash31(starCell);
            if (n > 0.9942) {
              float twinkle = smoothstep(0.9942, 1.0, n);
              col += vec3(0.90, 0.95, 1.0) * twinkle * uNightFactor * smoothstep(0.06, 0.32, h) * 1.25;
            }
          }

          // Stylized drifting anime cumulus clouds projected onto upper sky plane
          if (h > 0.03) {
            vec2 cloudUv = dir.xz / (h + 0.16) * 0.62;
            cloudUv += vec2(uTime * 0.0085, uTime * 0.0032);
            float c1 = fbm(cloudUv);
            float c2 = fbm(cloudUv * 2.1 - vec2(uTime * 0.004, 0.0));
            float density = c1 * 0.72 + c2 * 0.28;

            float threshold = mix(0.68, 0.36, clamp(uCloudCoverage, 0.0, 1.0));
            float cloudAlpha = smoothstep(threshold, threshold + 0.18, density);
            // Fade clouds smoothly near the horizon so they blend cleanly into distant mountains
            cloudAlpha *= smoothstep(0.03, 0.18, h);

            if (cloudAlpha > 0.005) {
              // Stylised 2-tone cel cloud shading + bright sun silver-lining
              float topLit = smoothstep(threshold + 0.02, threshold + 0.26, density);
              vec3 cCol = mix(uCloudShadowColor, uCloudColor, topLit);
              float silverLining = pow(sunDot, 6.0) * (1.0 - topLit * 0.5) * 0.55;
              cCol += uSunColor * silverLining;
              col = mix(col, cCol, cloudAlpha * 0.88);
            }
          }

          gl_FragColor = vec4(col, 1.0);
        }
      `,
    });

    this.mesh = new THREE.Mesh(geo, mat);
    this.mesh.frustumCulled = false;
  }

  update(
    zenith: THREE.Color,
    horizon: THREE.Color,
    sunDir: THREE.Vector3,
    sunColor: THREE.Color,
    nightFactor: number,
    cloudCoverage: number,
    cloudColor: THREE.Color,
    cloudShadowColor: THREE.Color,
  ): void {
    this.uniforms.uZenithColor.value.copy(zenith);
    this.uniforms.uHorizonColor.value.copy(horizon);
    this.uniforms.uGroundColor.value.copy(horizon).multiplyScalar(0.52);
    this.uniforms.uSunDir.value.copy(sunDir).normalize();
    this.uniforms.uSunColor.value.copy(sunColor);
    this.uniforms.uNightFactor.value = nightFactor;
    this.uniforms.uCloudCoverage.value = cloudCoverage;
    this.uniforms.uCloudColor.value.copy(cloudColor);
    this.uniforms.uCloudShadowColor.value.copy(cloudShadowColor);
  }

  tick(elapsed: number): void {
    this.uniforms.uTime.value = elapsed;
  }
}
