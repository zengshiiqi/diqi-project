import React, { useRef, useEffect, useCallback, useState } from 'react';
import { Detection } from '../types';
import { drawDetections, getClickedDetection } from '../utils/canvas';

interface Props {
  imageUrl: string;
  detections: Detection[];
  selectedId: string | null;
  hoveredId: string | null;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
}

export default function ImageCanvas({ imageUrl, detections, selectedId, hoveredId, onSelect, onHover }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const [scale, setScale] = useState(1);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      imgRef.current = img;
      const container = containerRef.current;
      if (container) {
        const s = Math.min(
          (container.clientWidth - 32) / img.naturalWidth,
          (container.clientHeight - 32) / img.naturalHeight,
          1.5
        );
        setScale(s);
      }
    };
    img.src = imageUrl;
  }, [imageUrl]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    canvas.width = img.naturalWidth * scale;
    canvas.height = img.naturalHeight * scale;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    drawDetections(ctx, img, detections, scale, selectedId, hoveredId);
  }, [imageUrl, detections, selectedId, hoveredId, scale]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    const rect = canvas.getBoundingClientRect();
    const d = getClickedDetection(detections, scale, img.naturalWidth, img.naturalHeight, e.clientX - rect.left, e.clientY - rect.top);
    onHover(d?.organism_id ?? null);
  }, [detections, scale, onHover]);

  const handleClick = useCallback((e: React.MouseEvent) => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    const rect = canvas.getBoundingClientRect();
    const d = getClickedDetection(detections, scale, img.naturalWidth, img.naturalHeight, e.clientX - rect.left, e.clientY - rect.top);
    if (d) onSelect(d.organism_id);
  }, [detections, scale, onSelect]);

  return (
    <div ref={containerRef} className="canvas-container" onWheel={(e) => { e.preventDefault(); setScale(s => Math.max(0.3, Math.min(3, s - e.deltaY * 0.001))); }}>
      <canvas ref={canvasRef} className="detection-canvas" onMouseMove={handleMouseMove} onMouseLeave={() => onHover(null)} onClick={handleClick} style={{ cursor: hoveredId ? 'pointer' : 'default' }} />
    </div>
  );
}
