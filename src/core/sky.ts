import * as THREE from 'three';

/**
 * Stylized Anime Sky Dome with smooth zenith-to-horizon gradient,
 * glowing sun/moon disc, atmospheric dusk halo, and subtle night stars.
 */
export class AnimeSkyDome {
  readonly mesh: THREE.Mesh;
  private readonly uniforms: {
    uZenithColor: { value: THREE.Color };
    uHorizonColor: { value: THREE.Color };
    uGroundColor: { value: THREE.Color };
    uSunDir: { value: THREE.Vector3 };
    uSunColor: { value: THREE.Color };
    uNightFactor: { value: number };
  };

  constructor() {
    this.uniforms = {
      uZenithColor: { value: new THREE.Color(0x4c8be0) },
      uHorizonColor: { value: new THREE.Color(0xcce7ff) },
      uGroundColor: { value: new THREE.Color(0x6d8774) },
      uSunDir: { value: new THREE.Vector3(0.4, 0.6, 0.5).normalize() },
      uSunColor: { value: new THREE.Color(0xfff4d4) },
      uNightFactor: { value: 0.0 },
    };

    const geo = new THREE.SphereGeometry(1250, 28, 18);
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
        uniform float uNightFactor;
        varying vec3 vWorldDir;

        float hash(vec3 p) {
          p = fract(p * 0.3183099 + 0.1);
          p *= 17.0;
          return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
        }

        void main() {
          vec3 dir = normalize(vWorldDir);
          float h = dir.y;

          vec3 col;
          if (h >= 0.0) {
            float t = pow(clamp(h, 0.0, 1.0), 0.55);
            col = mix(uHorizonColor, uZenithColor, t);
          } else {
            float t = pow(clamp(-h, 0.0, 1.0), 0.45);
            col = mix(uHorizonColor, uGroundColor, t);
          }

          // Sun / Moon disc + soft anime atmospheric bloom
          float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
          float halo = pow(sunDot, 10.0) * 0.38;
          float disc = smoothstep(0.9965, 0.9988, sunDot) * 1.4;
          col += uSunColor * (halo + disc);

          // Crisp anime starfield at night
          if (uNightFactor > 0.05 && h > 0.08) {
            vec3 starCell = floor(dir * 165.0);
            float n = hash(starCell);
            if (n > 0.9945) {
              float twinkle = smoothstep(0.9945, 1.0, n);
              col += vec3(0.88, 0.93, 1.0) * twinkle * uNightFactor * smoothstep(0.08, 0.35, h) * 1.2;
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
  ): void {
    this.uniforms.uZenithColor.value.copy(zenith);
    this.uniforms.uHorizonColor.value.copy(horizon);
    this.uniforms.uGroundColor.value.copy(horizon).multiplyScalar(0.55);
    this.uniforms.uSunDir.value.copy(sunDir).normalize();
    this.uniforms.uSunColor.value.copy(sunColor);
    this.uniforms.uNightFactor.value = nightFactor;
  }
}
