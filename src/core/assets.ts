import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import type { MaterialRegistry } from './palette';

export interface LoadedAsset {
  root: THREE.Group;
  lightAnchors: THREE.Vector3[];
}

export class AssetLoader {
  private readonly loader = new GLTFLoader();
  private readonly materials: MaterialRegistry;

  constructor(materials: MaterialRegistry) {
    this.materials = materials;
  }

  async loadGLB(url: string): Promise<LoadedAsset> {
    const gltf = await this.loader.loadAsync(url);
    const root = gltf.scene;
    const lightAnchors: THREE.Vector3[] = [];

    root.traverse((obj) => {
      if (obj.name.startsWith('LIGHT_')) {
        const pos = new THREE.Vector3();
        obj.getWorldPosition(pos);
        lightAnchors.push(pos);
      }

      if (obj instanceof THREE.Mesh) {
        obj.castShadow = true;
        obj.receiveShadow = true;

        if (Array.isArray(obj.material)) {
          obj.material = obj.material.map(
            (m) => this.materials.get(m.name) ?? m,
          );
        } else if (obj.material) {
          obj.material = this.materials.get(obj.material.name) ?? obj.material;
        }
      }
    });

    return { root, lightAnchors };
  }
}
