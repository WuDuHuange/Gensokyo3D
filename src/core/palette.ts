import * as THREE from 'three';

export interface PaletteSpec {
  color: number;
  roughness: number;
  metalness?: number;
  emissive?: number;
  emissiveIntensity?: number;
  flatShading?: boolean;
}

/**
 * Global material whitelist shared between Blender asset scripts and Three.js.
 * Any Blender material name matching a key here is mapped to this calibrated PBR material.
 */
export const PALETTE_SPECS: Record<string, PaletteSpec> = {
  // Architectural wood & shrine structures
  MAT_WOOD_DARK: { color: 0x4b3629, roughness: 0.85 },
  MAT_WOOD_WARM: { color: 0x8c5a38, roughness: 0.8 },
  MAT_WOOD_AGED: { color: 0x6f5b4b, roughness: 0.9 },
  MAT_VERMILION: { color: 0xc93b2b, roughness: 0.55 },
  MAT_PLASTER_WHITE: { color: 0xede6d8, roughness: 0.92 },

  // Roofs & tiles
  MAT_ROOF_THATCH: { color: 0x7c6a4e, roughness: 0.95 },
  MAT_ROOF_TILE_DARK: { color: 0x363b42, roughness: 0.72 },
  MAT_ROOF_COPPER_AGED: { color: 0x4c7c6f, roughness: 0.62, metalness: 0.25 },

  // Stone & ground
  MAT_STONE_LIGHT: { color: 0xa6a39a, roughness: 0.9 },
  MAT_STONE_DARK: { color: 0x67696d, roughness: 0.88 },
  MAT_STONE_MOSS: { color: 0x5c724d, roughness: 0.94 },

  // Metal & accents
  MAT_METAL_IRON: { color: 0x2f3338, roughness: 0.45, metalness: 0.75 },
  MAT_METAL_BRASS: { color: 0xc8a24b, roughness: 0.35, metalness: 0.8 },

  // Cloth, paper & emissive night lights
  MAT_CLOTH_WHITE: { color: 0xf4f1ea, roughness: 0.85 },
  MAT_CLOTH_RED: { color: 0xb82e2e, roughness: 0.82 },
  MAT_ROPE_STRAW: { color: 0xb89b63, roughness: 0.95 },
  MAT_LANTERN_PAPER: {
    color: 0xfff0d4,
    roughness: 0.6,
    emissive: 0xffa84c,
    emissiveIntensity: 0.0,
  },

  // Foliage
  MAT_LEAF_GREEN: { color: 0x4d7c42, roughness: 0.85, flatShading: true },
  MAT_LEAF_SAKURA: { color: 0xf2b5c4, roughness: 0.78, flatShading: true },
};

export class MaterialRegistry {
  private readonly cache = new Map<string, THREE.MeshStandardMaterial>();
  private readonly emissiveMaterials: THREE.MeshStandardMaterial[] = [];

  get(name: string): THREE.MeshStandardMaterial | null {
    const baseName = name.replace(/\.\d+$/, '');
    const spec = PALETTE_SPECS[baseName];
    if (!spec) return null;

    let mat = this.cache.get(baseName);
    if (!mat) {
      mat = new THREE.MeshStandardMaterial({
        name: baseName,
        color: spec.color,
        roughness: spec.roughness,
        metalness: spec.metalness ?? 0.0,
        emissive: spec.emissive ?? 0x000000,
        emissiveIntensity: spec.emissiveIntensity ?? 0.0,
        flatShading: spec.flatShading ?? false,
      });
      this.cache.set(baseName, mat);
      if (spec.emissive !== undefined) {
        this.emissiveMaterials.push(mat);
      }
    }
    return mat;
  }

  setNightGlowFactor(factor: number): void {
    const intensity = Math.max(0, Math.min(1, factor)) * 1.8;
    for (const mat of this.emissiveMaterials) {
      mat.emissiveIntensity = intensity;
    }
  }
}
