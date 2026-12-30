import * as THREE from 'three';
import type { AssetLoader } from './assets';
import { buildInstancedPropGroup, type InstanceTransform } from './instancing';
import type { LightingRig } from './lighting';
import { getShrineHeight } from './terrain';

export interface ChunkPlacementSpec {
  x: number;
  y?: number | 'terrain';
  yOffset?: number;
  z: number;
  rotY?: number;
  scale?: number;
}

export interface WorldChunkManifest {
  id: string;
  name: string;
  center: [number, number];
  loadRadius: number;
  batches: Record<string, ChunkPlacementSpec[]>;
}

interface ManagedChunk {
  url: string;
  center: THREE.Vector2;
  loadRadius: number;
  state: 'unloaded' | 'loading' | 'loaded';
  group: THREE.Group | null;
}

/**
 * Data-driven open-world Chunk Streaming Manager.
 * Loads declared chunk manifests on demand based on player/camera focus distance
 * and batches every GLB by material into InstancedMesh groups.
 */
export class WorldChunkManager {
  private readonly chunks: ManagedChunk[] = [];
  private readonly focus2D = new THREE.Vector2();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly assetLoader: AssetLoader,
    private readonly lighting: LightingRig,
  ) {}

  registerChunk(url: string, center: [number, number], loadRadius = 240): void {
    this.chunks.push({
      url,
      center: new THREE.Vector2(center[0], center[1]),
      loadRadius,
      state: 'unloaded',
      group: null,
    });
  }

  update(focusPoint: THREE.Vector3): void {
    this.focus2D.set(focusPoint.x, focusPoint.z);

    for (const chunk of this.chunks) {
      const dist = this.focus2D.distanceTo(chunk.center);
      if (dist <= chunk.loadRadius) {
        if (chunk.state === 'unloaded') {
          void this.loadChunk(chunk);
        } else if (chunk.group) {
          chunk.group.visible = true;
        }
      } else if (chunk.group && dist > chunk.loadRadius + 60) {
        chunk.group.visible = false;
      }
    }
  }

  private async loadChunk(chunk: ManagedChunk): Promise<void> {
    chunk.state = 'loading';
    try {
      const res = await fetch(chunk.url);
      if (!res.ok) throw new Error(`Failed to fetch chunk ${chunk.url}`);
      const manifest = (await res.json()) as WorldChunkManifest;

      const chunkGroup = new THREE.Group();
      chunkGroup.name = `chunk_${manifest.id}`;

      const entries = Object.entries(manifest.batches);
      await Promise.all(
        entries.map(async ([glbUrl, specs]) => {
          const asset = await this.assetLoader.loadGLB(glbUrl);
          const transforms: InstanceTransform[] = specs.map((s) => {
            const baseY = s.y === undefined || s.y === 'terrain' ? getShrineHeight(s.x, s.z) : s.y;
            return {
              x: s.x,
              y: baseY + (s.yOffset ?? 0),
              z: s.z,
              rotY: s.rotY ?? 0,
              scale: s.scale ?? 1,
            };
          });
          const { group, worldLightAnchors } = buildInstancedPropGroup(asset, transforms);
          chunkGroup.add(group);
          for (const anchor of worldLightAnchors) {
            this.lighting.registerNightLamp(anchor.position, anchor.name);
          }
        }),
      );

      this.scene.add(chunkGroup);
      chunk.group = chunkGroup;
      chunk.state = 'loaded';
    } catch (err) {
      chunk.state = 'unloaded';
      console.error(err);
    }
  }
}
