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

export interface ChunkLabelSpec {
  text: string;
  sub?: string;
  pos: [number, number, number];
}

export interface WorldChunkManifest {
  id: string;
  name: string;
  center: [number, number];
  loadRadius: number;
  labels?: ChunkLabelSpec[];
  batches: Record<string, ChunkPlacementSpec[]>;
}

interface FloatingLabelItem {
  worldPos: THREE.Vector3;
  el: HTMLDivElement;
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
  private readonly labels: FloatingLabelItem[] = [];
  private readonly focus2D = new THREE.Vector2();
  private readonly projVec = new THREE.Vector3();
  private readonly labelLayer: HTMLElement | null;

  constructor(
    private readonly scene: THREE.Scene,
    private readonly assetLoader: AssetLoader,
    private readonly lighting: LightingRig,
    labelLayer?: HTMLElement | null,
  ) {
    this.labelLayer = labelLayer ?? null;
  }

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

      if (manifest.labels && this.labelLayer) {
        for (const spec of manifest.labels) {
          const el = document.createElement('div');
          el.className = 'shop-label';
          el.innerHTML = `<span class="shop-label-title">${spec.text}</span>${
            spec.sub ? `<span class="shop-label-sub">${spec.sub}</span>` : ''
          }`;
          this.labelLayer.appendChild(el);
          this.labels.push({
            worldPos: new THREE.Vector3(...spec.pos),
            el,
          });
        }
      }
    } catch (err) {
      chunk.state = 'unloaded';
      console.error(err);
    }
  }

  /** Projects 3D shop signboard labels within 26m with 2D overlap suppression. */
  updateLabels(camera: THREE.PerspectiveCamera): void {
    if (this.labels.length === 0) return;
    const w = window.innerWidth;
    const h = window.innerHeight;

    const candidates: {
      item: FloatingLabelItem;
      dist: number;
      x: number;
      y: number;
    }[] = [];

    for (const item of this.labels) {
      const dist = camera.position.distanceTo(item.worldPos);
      if (dist > 26) {
        item.el.style.opacity = '0';
        continue;
      }
      this.projVec.copy(item.worldPos).project(camera);
      if (this.projVec.z > 1 || Math.abs(this.projVec.x) > 1.05 || Math.abs(this.projVec.y) > 1.05) {
        item.el.style.opacity = '0';
        continue;
      }
      candidates.push({
        item,
        dist,
        x: (this.projVec.x * 0.5 + 0.5) * w,
        y: (-this.projVec.y * 0.5 + 0.5) * h,
      });
    }

    // Closest labels win screen space; suppress overlapping pills behind them
    candidates.sort((a, b) => a.dist - b.dist);
    const placed: { x: number; y: number }[] = [];
    for (const c of candidates) {
      const overlaps = placed.some((p) => Math.abs(p.x - c.x) < 92 && Math.abs(p.y - c.y) < 42);
      if (overlaps) {
        c.item.el.style.opacity = '0';
        continue;
      }
      placed.push({ x: c.x, y: c.y });
      const fade = THREE.MathUtils.clamp((26 - c.dist) / 7, 0, 1);
      c.item.el.style.transform = `translate(-50%, -100%) translate3d(${c.x.toFixed(1)}px, ${c.y.toFixed(1)}px, 0)`;
      c.item.el.style.opacity = fade.toFixed(2);
    }
  }
}
