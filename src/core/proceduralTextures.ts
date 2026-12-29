import * as THREE from 'three';

export type TextureKind = 'wood' | 'stone' | 'tile' | 'plaster';

function makeCanvas(size = 256): [HTMLCanvasElement, CanvasRenderingContext2D] {
  const canvas = document.createElement('canvas');
  canvas.width = size;
  canvas.height = size;
  const ctx = canvas.getContext('2d')!;
  return [canvas, ctx];
}

function configureTileable(tex: THREE.CanvasTexture, repeat = 2): THREE.CanvasTexture {
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeat, repeat);
  tex.needsUpdate = true;
  return tex;
}

/**
 * Generates lightweight tileable procedural grayscale bump/detail maps on an offscreen canvas.
 * Zero external image downloads; gives flat palette materials crisp wood grain, roof tile,
 * granite speckle, and plaster texture.
 */
export class ProceduralTextureBank {
  private readonly cache = new Map<TextureKind, THREE.CanvasTexture>();

  get(kind: TextureKind): THREE.CanvasTexture {
    let tex = this.cache.get(kind);
    if (tex) return tex;

    const size = 256;
    const [canvas, ctx] = makeCanvas(size);

    if (kind === 'wood') {
      ctx.fillStyle = '#c8c8c8';
      ctx.fillRect(0, 0, size, size);
      for (let i = 0; i < 64; i++) {
        const y = (i / 64) * size;
        const shade = 180 + Math.round(Math.sin(i * 1.7) * 28 + Math.cos(i * 0.6) * 18);
        ctx.strokeStyle = `rgb(${shade},${shade},${shade})`;
        ctx.lineWidth = 2 + (i % 3);
        ctx.beginPath();
        ctx.moveTo(0, y);
        for (let x = 0; x <= size; x += 16) {
          ctx.lineTo(x, y + Math.sin(x * 0.05 + i) * 2.2);
        }
        ctx.stroke();
      }
      tex = configureTileable(new THREE.CanvasTexture(canvas), 2);
    } else if (kind === 'stone') {
      ctx.fillStyle = '#bebebe';
      ctx.fillRect(0, 0, size, size);
      let seed = 1337;
      const rand = () => {
        seed = (seed * 16807) % 2147483647;
        return (seed - 1) / 2147483646;
      };
      for (let i = 0; i < 900; i++) {
        const x = rand() * size;
        const y = rand() * size;
        const r = 1.5 + rand() * 4.5;
        const v = Math.round(135 + rand() * 95);
        ctx.fillStyle = `rgba(${v},${v},${v},0.45)`;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.fill();
      }
      tex = configureTileable(new THREE.CanvasTexture(canvas), 3);
    } else if (kind === 'tile') {
      ctx.fillStyle = '#b4b4b4';
      ctx.fillRect(0, 0, size, size);
      const cols = 8;
      const rows = 8;
      const cw = size / cols;
      const rh = size / rows;
      for (let r = 0; r < rows; r++) {
        for (let c = 0; c < cols; c++) {
          const x = c * cw;
          const y = r * rh;
          const grad = ctx.createLinearGradient(x, y, x + cw, y);
          grad.addColorStop(0, '#909090');
          grad.addColorStop(0.5, '#dcdcdc');
          grad.addColorStop(1, '#8c8c8c');
          ctx.fillStyle = grad;
          ctx.fillRect(x + 1, y + 1, cw - 2, rh - 2);
          ctx.fillStyle = '#6e6e6e';
          ctx.fillRect(x, y + rh - 2, cw, 2);
        }
      }
      tex = configureTileable(new THREE.CanvasTexture(canvas), 3);
    } else {
      // Subtle plaster micro-grain
      ctx.fillStyle = '#e0e0e0';
      ctx.fillRect(0, 0, size, size);
      let seed = 4242;
      const rand = () => {
        seed = (seed * 16807) % 2147483647;
        return (seed - 1) / 2147483646;
      };
      for (let i = 0; i < 600; i++) {
        const v = Math.round(205 + rand() * 38);
        ctx.fillStyle = `rgba(${v},${v},${v},0.35)`;
        ctx.fillRect(rand() * size, rand() * size, 3, 3);
      }
      tex = configureTileable(new THREE.CanvasTexture(canvas), 2);
    }

    this.cache.set(kind, tex);
    return tex;
  }
}
