import React from 'react';
import { Detection } from '../types';
import { getColor } from '../utils/canvas';

interface Props {
  detections: Detection[];
  selectedId: string | null;
  hoveredId: string | null;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
}

export default function DetectionList({ detections, selectedId, hoveredId, onSelect, onHover }: Props) {
  return (
    <div className="detection-list">
      <h3 className="detection-list-title">🔍 检测结果 ({detections.length})</h3>
      {detections.length === 0 && <p className="detection-empty">未识别到底栖生物</p>}
      {detections.map((d, i) => {
        const color = getColor(d.organism_id);
        const isSelected = d.organism_id === selectedId;
        const isHovered = d.organism_id === hoveredId;
        return (
          <div
            key={d.organism_id + i}
            className={`detection-item ${isSelected ? 'selected' : ''} ${isHovered ? 'hovered' : ''}`}
            style={{ borderLeftColor: color }}
            onClick={() => onSelect(d.organism_id)}
            onMouseEnter={() => onHover(d.organism_id)}
            onMouseLeave={() => onHover(null)}
          >
            <span className="detection-color-dot" style={{ background: color }} />
            <div className="detection-info">
              <span className="detection-name">{d.name_cn}</span>
              <span className="detection-sci">{d.name_scientific}</span>
            </div>
            <span className="detection-confidence" style={{ color }}>{(d.confidence * 100).toFixed(0)}%</span>
          </div>
        );
      })}
    </div>
  );
}
