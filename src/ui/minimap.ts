import * as THREE from 'three';
import {
  getEastRoadCenterX,
  MISTY_LAKE_CENTER_X,
  MISTY_LAKE_CENTER_Z,
  SDM_CENTER_X,
  SDM_CENTER_Z,
  VILLAGE_OFFSET_X,
} from '../core/terrain';

/**
 * Washi-parchment style 2D Cartographic Minimap (inspired by remilya.dev/Gensokyo)
 * showing Hakurei Shrine, Human Village, Misty Lake, Scarlet Devil Mansion, and live player arrow.
 */
export class GensokyoMinimap {
  private readonly ctx: CanvasRenderingContext2D;
  private readonly w: number;
  private readonly h: number;

  // World bounds mapped onto minimap canvas covering all 3 major regions
  private readonly minX = -70;
  private readonly maxX = 520;
  private readonly minZ = -60;
  private readonly maxZ = 640;

  constructor(canvas: HTMLCanvasElement) {
    this.w = canvas.width;
    this.h = canvas.height;
    this.ctx = canvas.getContext('2d')!;
  }

  private toCanvas(x: number, z: number): [number, number] {
    const u = (x - this.minX) / (this.maxX - this.minX);
    const v = (z - this.minZ) / (this.maxZ - this.minZ);
    return [u * this.w, v * this.h];
  }

  update(playerPos: THREE.Vector3, forwardDir: THREE.Vector3): void {
    const ctx = this.ctx;
    ctx.clearRect(0, 0, this.w, this.h);

    // Aged washi parchment background
    ctx.fillStyle = '#efe5cf';
    ctx.fillRect(0, 0, this.w, this.h);

    // Subtle elevation wash for Hakurei hills (top-left) and sightline hillock
    const [shX, shY] = this.toCanvas(0, 0);
    const hillGrad = ctx.createRadialGradient(shX, shY, 4, shX, shY, 42);
    hillGrad.addColorStop(0, 'rgba(130, 158, 108, 0.55)');
    hillGrad.addColorStop(1, 'rgba(130, 158, 108, 0.0)');
    ctx.fillStyle = hillGrad;
    ctx.fillRect(0, 0, this.w, this.h);

    const [mhX, mhY] = this.toCanvas(42, 195);
    ctx.fillStyle = 'rgba(112, 142, 96, 0.35)';
    ctx.beginPath();
    ctx.arc(mhX, mhY, 22, 0, Math.PI * 2);
    ctx.fill();

    // West Shrine Pond
    const [pX, pY] = this.toCanvas(-19.5, 2.5);
    ctx.fillStyle = '#4ba5ad';
    ctx.beginPath();
    ctx.arc(pX, pY, 3.2, 0, Math.PI * 2);
    ctx.fill();

    // Human Village Moat Canal
    ctx.strokeStyle = '#4ba5ad';
    ctx.lineWidth = 3.2;
    ctx.beginPath();
    for (let x = VILLAGE_OFFSET_X - 75; x <= VILLAGE_OFFSET_X + 75; x += 10) {
      const z = 359 + Math.sin((x - VILLAGE_OFFSET_X) * 0.025) * 3.5;
      const [cx, cy] = this.toCanvas(x, z);
      if (x === VILLAGE_OFFSET_X - 75) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    }
    ctx.stroke();

    // Winding East Forest Mountain Road
    ctx.strokeStyle = '#9c7c52';
    ctx.lineWidth = 2.4;
    ctx.beginPath();
    for (let z = 0; z <= 424; z += 8) {
      const rx = z <= 78 ? 0 : getEastRoadCenterX(z);
      const [cx, cy] = this.toCanvas(rx, z);
      if (z === 0) ctx.moveTo(cx, cy);
      else ctx.lineTo(cx, cy);
    }
    ctx.stroke();

    // Human Village walled street footprint
    const [vX0, vY0] = this.toCanvas(VILLAGE_OFFSET_X - 24, 368);
    const [vX1, vY1] = this.toCanvas(VILLAGE_OFFSET_X + 24, 444);
    ctx.fillStyle = 'rgba(120, 108, 92, 0.35)';
    ctx.strokeStyle = 'rgba(84, 66, 52, 0.65)';
    ctx.lineWidth = 1;
    ctx.fillRect(vX0, vY0, vX1 - vX0, vY1 - vY0);
    ctx.strokeRect(vX0, vY0, vX1 - vX0, vY1 - vY0);

    // Misty Lake elliptical blue basin
    const [mlX, mlY] = this.toCanvas(MISTY_LAKE_CENTER_X, MISTY_LAKE_CENTER_Z);
    ctx.fillStyle = 'rgba(75, 165, 173, 0.72)';
    ctx.strokeStyle = 'rgba(42, 110, 125, 0.65)';
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.ellipse(mlX, mlY, 20, 14, 0, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();

    // Landmark pins & labels
    ctx.fillStyle = '#c93b2b';
    ctx.beginPath();
    ctx.arc(shX, shY, 3.2, 0, Math.PI * 2);
    ctx.fill();

    const [btX, btY] = this.toCanvas(VILLAGE_OFFSET_X, 424);
    ctx.fillStyle = '#3b4a5e';
    ctx.beginPath();
    ctx.arc(btX, btY, 3.2, 0, Math.PI * 2);
    ctx.fill();

    const [sdmX, sdmY] = this.toCanvas(SDM_CENTER_X + 18, SDM_CENTER_Z);
    ctx.fillStyle = '#9e2020';
    ctx.beginPath();
    ctx.arc(sdmX, sdmY, 3.5, 0, Math.PI * 2);
    ctx.fill();

    ctx.font = 'bold 9.5px "PingFang SC", "Microsoft YaHei", sans-serif';
    ctx.fillStyle = '#3a2b22';
    ctx.fillText('博丽神社', shX + 5, shY + 3);
    ctx.fillText('人间之里', btX - 24, btY - 8);
    ctx.fillText('雾之湖', mlX - 15, mlY + 3);
    ctx.fillText('红魔馆', sdmX - 22, sdmY - 7);

    // Compass rose hint
    ctx.font = 'bold 9px monospace';
    ctx.fillStyle = 'rgba(58, 43, 34, 0.72)';
    ctx.fillText('N↑', this.w - 20, 13);

    // Live player / camera arrow
    const [uX, uY] = this.toCanvas(playerPos.x, playerPos.z);
    const clampedX = Math.max(6, Math.min(this.w - 6, uX));
    const clampedY = Math.max(6, Math.min(this.h - 6, uY));
    const ang = Math.atan2(forwardDir.z, forwardDir.x);

    ctx.save();
    ctx.translate(clampedX, clampedY);
    ctx.rotate(ang);
    ctx.fillStyle = '#d93829';
    ctx.strokeStyle = '#fff9f0';
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    ctx.moveTo(6, 0);
    ctx.lineTo(-4.5, -4);
    ctx.lineTo(-2.5, 0);
    ctx.lineTo(-4.5, 4);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.restore();
  }
}
