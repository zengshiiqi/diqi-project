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

/** 获取最终展示用的品种名称（L3 > L2 > L1） */
function getBestName(d: Detection): { name: string; sci: string; conf: number; id: string; source: string } {
  if (d.l3_status === 'verified' && d.l3_name_cn) {
    return { name: d.l3_name_cn, sci: d.l3_name_scientific || '', conf: d.l3_confidence ?? 0, id: d.l3_organism_id || '', source: 'L3' };
  }
  if (d.l2_status === 'matched' && d.l2_name_cn) {
    return { name: d.l2_name_cn, sci: d.l2_name_scientific || '', conf: d.l2_confidence ?? 0, id: d.l2_organism_id || '', source: 'L2' };
  }
  return { name: d.name_cn, sci: d.name_scientific, conf: d.confidence, id: d.organism_id, source: 'L1' };
}

export default function DetectionList({ detections, selectedId, hoveredId, onSelect, onHover }: Props) {
  return (
    <div className="detection-list">
      <h3 className="detection-list-title">🔍 检测结果 ({detections.length})</h3>
      {detections.length === 0 && <p className="detection-empty">未识别到底栖生物</p>}
      {detections.map((d, i) => {
        const color = getColor(d.organism_id);
        const best = getBestName(d);
        const isSelected = best.id === selectedId;
        const isHovered = best.id === hoveredId;
        const hasL2 = d.l2_status === 'matched';
        const hasL3 = d.l3_status === 'verified';
        const isUncertain = d.l3_status === 'uncertain' || (!hasL3 && d.l2_status === 'unknown');

        return (
          <div
            key={best.id + i}
            className={`detection-item ${isSelected ? 'selected' : ''} ${isHovered ? 'hovered' : ''}`}
            style={{ borderLeftColor: color }}
            onClick={() => onSelect(best.id)}
            onMouseEnter={() => onHover(best.id)}
            onMouseLeave={() => onHover(null)}
          >
            <span className="detection-color-dot" style={{ background: color }} />
            <div className="detection-info">
              <span className="detection-name">{best.name}</span>
              <span className="detection-sci">{best.sci}</span>
              {hasL3 && (
                <span className="l2-badge l3-badge-verified" title="L3 多模态验证通过">
                  ✓ L3
                </span>
              )}
              {hasL2 && !hasL3 && (
                <span className="l2-badge l2-badge-matched" title="L2 细粒度确认">
                  ✓ L2
                </span>
              )}
              {isUncertain && (
                <span className="l2-badge l2-badge-unknown" title="待人工确认或补充数据">
                  ⚠ 待确认
                </span>
              )}
            </div>
            <span className="detection-confidence" style={{ color }}>
              {(best.conf * 100).toFixed(0)}%
            </span>
          </div>
        );
      })}
    </div>
  );
}
