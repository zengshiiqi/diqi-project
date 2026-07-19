import { Detection } from '../types';

const COLORS: Record<string, string> = { l1: '#22c55e', l2: '#3b82f6', l3: '#f97316' };

export function getColor(organismId: string): string {
  return COLORS[organismId] || '#ef4444';
}

export function drawDetections(
  ctx: CanvasRenderingContext2D,
  img: HTMLImageElement,
  detections: Detection[],
  scale: number,
  selectedId: string | null,
  hoveredId: string | null
): void {
  const w = img.naturalWidth * scale;
  const h = img.naturalHeight * scale;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.drawImage(img, 0, 0, w, h);

  for (const d of detections) {
    const { x, y, width, height } = d.bbox;
    const bx = x * w, by = y * h, bw = width * w, bh = height * h;
    const color = getColor(d.organism_id);
    const isActive = d.organism_id === selectedId;
    const isHovered = d.organism_id === hoveredId;
    const lineWidth = isActive ? 4 : isHovered ? 3 : 2;
    const alpha = isActive || isHovered ? 1 : 0.85;

    ctx.fillStyle = color + '26';
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha;
    ctx.lineWidth = lineWidth;
    ctx.strokeRect(bx, by, bw, bh);
    ctx.globalAlpha = 1;

    const label = `${d.name_cn} ${(d.confidence * 100).toFixed(0)}%`;
    ctx.font = 'bold 14px "Microsoft YaHei", "PingFang SC", sans-serif';
    const textW = ctx.measureText(label).width + 12;
    const labelY = Math.max(by - 26, 0);
    ctx.fillStyle = color;
    ctx.fillRect(bx, labelY, textW, 24);
    ctx.fillStyle = '#fff';
    ctx.fillText(label, bx + 6, labelY + 17);
  }
}

export function getClickedDetection(
  detections: Detection[], scale: number,
  imgW: number, imgH: number, mouseX: number, mouseY: number
): Detection | null {
  for (const d of [...detections].reverse()) {
    const bx = d.bbox.x * imgW * scale, by = d.bbox.y * imgH * scale;
    const bw = d.bbox.width * imgW * scale, bh = d.bbox.height * imgH * scale;
    if (mouseX >= bx && mouseX <= bx + bw && mouseY >= by && mouseY <= by + bh) return d;
  }
  return null;
}
