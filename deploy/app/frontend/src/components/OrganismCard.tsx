import React from 'react';
import { OrganismDetail } from '../types';
import { getColor } from '../utils/canvas';

interface Props {
  organism: OrganismDetail | null;
  loading: boolean;
}

function Skeleton() {
  return (
    <div className="organism-card skeleton">
      <div className="skeleton-line w-3/4" />
      <div className="skeleton-line w-1/2" />
      <div className="skeleton-line w-full" />
      <div className="skeleton-line w-2/3" />
    </div>
  );
}

function Empty() {
  return (
    <div className="organism-card empty">
      <p>👈 点击左侧检测框或列表项查看生物详细信息</p>
    </div>
  );
}

export default function OrganismCard({ organism, loading }: Props) {
  if (loading) return <Skeleton />;
  if (!organism) return <Empty />;

  const color = getColor(organism.organism_id);

  return (
    <div className="organism-card" style={{ borderTopColor: color }}>
      <div className="organism-card-header">
        <span className="organism-color-dot" style={{ background: color }} />
        <div>
          <h2 className="organism-name-cn">{organism.name_cn}</h2>
          <p className="organism-name-sci">{organism.name_scientific}</p>
        </div>
      </div>

      <div className="organism-section">
        <h4>📊 分类信息</h4>
        <div className="organism-tags">
          {organism.taxonomy.phylum && <span className="tag">门: {organism.taxonomy.phylum}</span>}
          {organism.taxonomy.class_name && <span className="tag">纲: {organism.taxonomy.class_name}</span>}
          {organism.taxonomy.order && <span className="tag">目: {organism.taxonomy.order}</span>}
          {organism.taxonomy.family && <span className="tag">科: {organism.taxonomy.family}</span>}
        </div>
      </div>

      <div className="organism-section">
        <h4>🔬 形态特征</h4>
        <dl className="organism-dl">
          {organism.characteristics.body_size && <><dt>体型</dt><dd>{organism.characteristics.body_size}</dd></>}
          {organism.characteristics.color_desc && <><dt>体色</dt><dd>{organism.characteristics.color_desc}</dd></>}
          {organism.characteristics.habitat && <><dt>生境</dt><dd>{organism.characteristics.habitat}</dd></>}
          {organism.characteristics.sensitivity && <><dt>耐污性</dt><dd>{organism.characteristics.sensitivity}</dd></>}
        </dl>
      </div>

      <div className="organism-section">
        <h4>🌍 生态习性</h4>
        <dl className="organism-dl">
          {organism.ecology.feeding && <><dt>食性</dt><dd>{organism.ecology.feeding}</dd></>}
          {organism.ecology.reproduction && <><dt>繁殖</dt><dd>{organism.ecology.reproduction}</dd></>}
          {organism.ecology.distribution && <><dt>分布</dt><dd>{organism.ecology.distribution}</dd></>}
        </dl>
      </div>

      {organism.reference && (
        <div className="organism-section">
          <h4>📚 参考文献</h4>
          <p className="organism-reference">{organism.reference}</p>
        </div>
      )}
    </div>
  );
}
