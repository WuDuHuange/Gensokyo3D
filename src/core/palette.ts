import * as THREE from 'three';
import { ProceduralTextureBank, type TextureKind } from './proceduralTextures';

export type RenderStyle = 'anime' | 'pbr';

export interface PaletteSpec {
  color: number;
  roughness: number;
  metalness?: number;
  emissive?: number;
  emissiveIntensity?: number;
  flatShading?: boolean;
  rimStrength?: number;
  textureKind?: TextureKind;
  bumpScale?: number;
}

/**
 * Global material whitelist shared between Blender asset scripts and Three.js.
 * Supports seamless toggling between Anime Cel-Shaded (Toon + Rim) and PBR styles,
 * enhanced with zero-download procedural micro-textures.
 */
export const PALETTE_SPECS: Record<string, PaletteSpec> = {
  // Architectural wood & shrine structures
  MAT_WOOD_DARK: { color: 0x4f392c, roughness: 0.85, rimStrength: 0.14, textureKind: 'wood', bumpScale: 0.025 },
  MAT_WOOD_WARM: { color: 0x9b6540, roughness: 0.8, rimStrength: 0.18, textureKind: 'wood', bumpScale: 0.022 },
  MAT_WOOD_AGED: { color: 0x7a6553, roughness: 0.9, rimStrength: 0.12, textureKind: 'wood', bumpScale: 0.032 },
  MAT_VERMILION: { color: 0xd94130, roughness: 0.55, rimStrength: 0.28, textureKind: 'wood', bumpScale: 0.012 },
  MAT_PLASTER_WHITE: { color: 0xf4eee2, roughness: 0.92, rimStrength: 0.16, textureKind: 'plaster', bumpScale: 0.018 },

  // Roofs & tiles
  MAT_ROOF_THATCH: { color: 0x867255, roughness: 0.95, rimStrength: 0.14, textureKind: 'wood', bumpScale: 0.04 },
  MAT_ROOF_TILE_DARK: { color: 0x3b424d, roughness: 0.72, rimStrength: 0.24, textureKind: 'tile', bumpScale: 0.035 },
  MAT_ROOF_COPPER_AGED: { color: 0x528879, roughness: 0.62, metalness: 0.25, rimStrength: 0.22, textureKind: 'plaster', bumpScale: 0.015 },

  // Stone & ground
  MAT_STONE_LIGHT: { color: 0xb2afa5, roughness: 0.9, rimStrength: 0.12, textureKind: 'stone', bumpScale: 0.032 },
  MAT_STONE_DARK: { color: 0x6f737a, roughness: 0.88, rimStrength: 0.14, textureKind: 'stone', bumpScale: 0.038 },
  MAT_STONE_MOSS: { color: 0x647d53, roughness: 0.94, rimStrength: 0.16, textureKind: 'stone', bumpScale: 0.042 },

  // Metal & accents
  MAT_METAL_IRON: { color: 0x343942, roughness: 0.45, metalness: 0.75, rimStrength: 0.26 },
  MAT_METAL_BRASS: { color: 0xd9b052, roughness: 0.35, metalness: 0.8, rimStrength: 0.34 },

  // Cloth, paper & emissive night lights
  MAT_CLOTH_WHITE: { color: 0xf8f5ef, roughness: 0.85, rimStrength: 0.22 },
  MAT_CLOTH_RED: { color: 0xc93535, roughness: 0.82, rimStrength: 0.24 },
  MAT_ROPE_STRAW: { color: 0xc7a86b, roughness: 0.95, rimStrength: 0.18 },
  MAT_LANTERN_PAPER: {
    color: 0xfff3db,
    roughness: 0.6,
    emissive: 0xffae4a,
    emissiveIntensity: 0.0,
    rimStrength: 0.1,
  },

  // Foliage
  MAT_LEAF_GREEN: { color: 0x4e8546, roughness: 0.85, flatShading: true, rimStrength: 0.25 },
  MAT_LEAF_SAKURA: { color: 0xffbfd0, roughness: 0.78, flatShading: true, rimStrength: 0.38 },
};

function createAnimeGradientMap(): THREE.DataTexture {
  // 4-band stylized cel-shading ramp: cool shadow -> soft mid -> lit -> bright highlight
  const data = new Uint8Array([
    118, 118, 128, 255,
    172, 174, 182, 255,
    224, 224, 224, 255,
    255, 255, 255, 255,
  ]);
  const tex = new THREE.DataTexture(data, 4, 1, THREE.RGBAFormat);
  tex.minFilter = THREE.NearestFilter;
  tex.magFilter = THREE.NearestFilter;
  tex.generateMipmaps = false;
  tex.needsUpdate = true;
  return tex;
}

export class MaterialRegistry {
  private style: RenderStyle = 'anime';
  private readonly gradientMap = createAnimeGradientMap();
  private readonly texBank = new ProceduralTextureBank();
  private readonly toonCache = new Map<string, THREE.MeshToonMaterial>();
  private readonly pbrCache = new Map<string, THREE.MeshStandardMaterial>();
  private readonly rimUniforms = {
    uRimColor: { value: new THREE.Color(0xfff1d6) },
    uRimFactor: { value: 1.0 },
  };
  private nightGlowFactor = 0;

  getStyle(): RenderStyle {
    return this.style;
  }

  setStyle(style: RenderStyle): void {
    this.style = style;
  }

  getGradientMap(): THREE.DataTexture {
    return this.gradientMap;
  }

  setRimLight(color: THREE.Color, factor: number): void {
    this.rimUniforms.uRimColor.value.copy(color);
    this.rimUniforms.uRimFactor.value = factor;
  }

  private buildToonMaterial(baseName: string, spec: PaletteSpec): THREE.MeshToonMaterial {
    const bumpMap = spec.textureKind ? this.texBank.get(spec.textureKind) : null;
    const mat = new THREE.MeshToonMaterial({
      name: baseName,
      color: spec.color,
      gradientMap: this.gradientMap,
      bumpMap,
      bumpScale: spec.bumpScale ?? 0.02,
      emissive: spec.emissive ?? 0x000000,
      emissiveIntensity: spec.emissive !== undefined ? this.nightGlowFactor * 2.2 : 0.0,
    });

    const rimStrength = spec.rimStrength ?? 0.2;
    mat.onBeforeCompile = (shader) => {
      shader.uniforms.uRimColor = this.rimUniforms.uRimColor;
      shader.uniforms.uRimFactor = this.rimUniforms.uRimFactor;
      shader.uniforms.uRimStrength = { value: rimStrength };
      shader.fragmentShader = shader.fragmentShader
        .replace(
          '#include <common>',
          `#include <common>
          uniform vec3 uRimColor;
          uniform float uRimFactor;
          uniform float uRimStrength;`,
        )
        .replace(
          '#include <dithering_fragment>',
          `vec3 viewDir = normalize(vViewPosition);
          float fresnel = pow(1.0 - clamp(dot(normalize(normal), viewDir), 0.0, 1.0), 3.0);
          gl_FragColor.rgb += uRimColor * fresnel * uRimStrength * uRimFactor;
          #include <dithering_fragment>`,
        );
    };
    mat.customProgramCacheKey = () => `anime_toon_${rimStrength.toFixed(2)}`;
    return mat;
  }

  private buildPbrMaterial(baseName: string, spec: PaletteSpec): THREE.MeshStandardMaterial {
    const bumpMap = spec.textureKind ? this.texBank.get(spec.textureKind) : null;
    return new THREE.MeshStandardMaterial({
      name: baseName,
      color: spec.color,
      roughness: spec.roughness,
      metalness: spec.metalness ?? 0.0,
      bumpMap,
      bumpScale: spec.bumpScale ?? 0.02,
      emissive: spec.emissive ?? 0x000000,
      emissiveIntensity: spec.emissive !== undefined ? this.nightGlowFactor * 1.9 : 0.0,
      flatShading: spec.flatShading ?? false,
    });
  }

  get(name: string, styleOverride?: RenderStyle): THREE.Material | null {
    const baseName = name.replace(/\.\d+$/, '');
    const spec = PALETTE_SPECS[baseName];
    if (!spec) return null;

    const targetStyle = styleOverride ?? this.style;
    if (targetStyle === 'anime') {
      let mat = this.toonCache.get(baseName);
      if (!mat) {
        mat = this.buildToonMaterial(baseName, spec);
        this.toonCache.set(baseName, mat);
      }
      return mat;
    }

    let mat = this.pbrCache.get(baseName);
    if (!mat) {
      mat = this.buildPbrMaterial(baseName, spec);
      this.pbrCache.set(baseName, mat);
    }
    return mat;
  }

  /** Swap all palette-managed materials in a scene between Anime Toon and PBR without reloading GLBs. */
  applyStyleToScene(root: THREE.Object3D, style: RenderStyle): void {
    this.style = style;
    root.traverse((obj) => {
      if (!(obj instanceof THREE.Mesh)) return;
      if (Array.isArray(obj.material)) {
        obj.material = obj.material.map((m) => this.get(m.name, style) ?? m);
      } else if (obj.material) {
        obj.material = this.get(obj.material.name, style) ?? obj.material;
      }
    });
  }

  setNightGlowFactor(factor: number): void {
    this.nightGlowFactor = Math.max(0, Math.min(1, factor));
    // Tuned below bloom blow-out threshold so lantern lattice & shoji details stay crisp
    const toonIntensity = this.nightGlowFactor * 1.15;
    const pbrIntensity = this.nightGlowFactor * 1.15;

    for (const [name, mat] of this.toonCache) {
      if (PALETTE_SPECS[name]?.emissive !== undefined) {
        mat.emissiveIntensity = toonIntensity;
      }
    }
    for (const [name, mat] of this.pbrCache) {
      if (PALETTE_SPECS[name]?.emissive !== undefined) {
        mat.emissiveIntensity = pbrIntensity;
      }
    }
  }
}
