import React, { useState, useCallback, useRef } from 'react';
import axios from 'axios';
import { Detection, OrganismDetail } from './types';
import './App.css';

/* ======== 工具函数 ======== */
function buildBreadcrumb(t: any): string[] {
  const parts: string[] = [];
  if (t.kingdom) parts.push(t.kingdom);
  if (t.phylum) parts.push(t.phylum);
  if (t.class) parts.push(t.class);
  if (t.order) parts.push(t.order);
  if (t.family) parts.push(t.family);
  if (t.genus) parts.push(t.genus);
  if (t.species) parts.push(t.species);
  return parts;
}

const FEATURE_COLORS = ['#0f766e', '#3b82f6', '#f97316', '#8b5cf6', '#ec4899'];
const FEATURE_ICONS = ['📐', '🦿', '🔬', '🦷', '🏞️'];
const FEATURE_LABELS = ['体型与轮廓', '附肢特征', '体表纹理', '口器结构', '栖息姿态'];

interface PartSlot {
  key: string; label: string; icon: string; hint: string;
}

const DETAIL_SLOTS: PartSlot[] = [
  { key: 'detail1', label: '局部特征 1', icon: '🔬', hint: '口器/触角/尾鳃/翅等' },
  { key: 'detail2', label: '局部特征 2', icon: '🔬', hint: '口器/触角/尾鳃/翅等' },
  { key: 'detail3', label: '局部特征 3', icon: '🔬', hint: '口器/触角/尾鳃/翅等' },
  { key: 'detail4', label: '局部特征 4', icon: '🔬', hint: '口器/触角/尾鳃/翅等' },
];

/* ======== 置信度徽章 ======== */
function ConfidenceBadge({ conf }: { conf: number }) {
  if (conf >= 0.8) return <span className="badge badge-high">✓ 高置信度，直接通过</span>;
  if (conf >= 0.5) return <span className="badge badge-medium">⚠ 中等置信度，建议复核</span>;
  return <span className="badge badge-low">✗ 低置信度，需人工鉴定</span>;
}

/* ======== 分析结果接口 ======== */
interface AnalyzeResult {
  image_id: string;
  filename: string;
  l1_detections: Detection[];
  l1_image_with_boxes: string | null;
  l2_results: L2PartResult[];
  l1_count: number;
  l2_detail_count: number;
}
interface L2PartResult {
  part: string;
  part_label: string;
  image_id: string;
  prediction: {
    status: string;
    message: string;
    suggestions: string[];
  };
}

export default function App() {
  const [phase, setPhase] = useState<'upload' | 'analyzing' | 'result' | 'detail'>('upload');

  // 上传文件状态
  const [fullBody, setFullBody] = useState<File | null>(null);
  const [fullBodyPreview, setFullBodyPreview] = useState('');
  const [detailFiles, setDetailFiles] = useState<Record<string, File | null>>({});
  const [detailPreviews, setDetailPreviews] = useState<Record<string, string>>({});

  // 分析结果
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [error, setError] = useState('');
  const [selectedL1Idx, setSelectedL1Idx] = useState(0);

  // 生物详情
  const [organism, setOrganism] = useState<OrganismDetail | null>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  const fileInputRefs = useRef<Record<string, HTMLInputElement | null>>({});

  /* ======== 文件选择 ======== */
  const handleFullBodySelect = useCallback((file: File) => {
    setFullBody(file);
    setFullBodyPreview(URL.createObjectURL(file));
  }, []);

  const handleDetailSelect = useCallback((slotKey: string, file: File) => {
    setDetailFiles(prev => ({ ...prev, [slotKey]: file }));
    setDetailPreviews(prev => ({ ...prev, [slotKey]: URL.createObjectURL(file) }));
  }, []);

  const removeDetail = useCallback((slotKey: string) => {
    setDetailFiles(prev => ({ ...prev, [slotKey]: null }));
    setDetailPreviews(prev => {
      const n = { ...prev };
      delete n[slotKey];
      return n;
    });
  }, []);

  /* ======== 开始分析 ======== */
  const handleAnalyze = useCallback(async () => {
    if (!fullBody) return;
    setError('');
    setPhase('analyzing');

    try {
      const form = new FormData();
      form.append('full_body', fullBody);

      for (const slot of DETAIL_SLOTS) {
        const f = detailFiles[slot.key];
        if (f) form.append(slot.key, f);
      }

      const resp = await axios.post('/api/analyze', form, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 60000,
      });
      setResult(resp.data);
      setPhase('result');

      // 加载第一个检测目标的详情
      if (resp.data.l1_detections.length > 0) {
        loadOrganism(resp.data.l1_detections[0].organism_id);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || '分析失败');
      setPhase('upload');
    }
  }, [fullBody, detailFiles]);

  /* ======== 加载生物详情 ======== */
  const loadOrganism = useCallback(async (orgId: string) => {
    if (!orgId) return;
    setLoadingDetail(true);
    try {
      const resp = await axios.get(`/api/organisms/${orgId}`);
      setOrganism(resp.data);
    } catch {
      setOrganism(null);
    } finally {
      setLoadingDetail(false);
    }
  }, []);

  const handleReset = useCallback(() => {
    setPhase('upload');
    setResult(null);
    setOrganism(null);
    setError('');
    setSelectedL1Idx(0);
  }, []);

  const det = result?.l1_detections[selectedL1Idx] ?? null;
  const addedDetailKeys = DETAIL_SLOTS.filter(s => detailFiles[s.key]).length;

  /* ======== 上传界面 ======== */
  const renderUpload = () => (
    <div className="analyze-layout">
      {/* 左：整体图 */}
      <div className="upload-section">
        <div className="section-badge required">必需</div>
        <div className="section-title">📷 整体图</div>
        <div className="section-desc">标本完整背面或腹面照片</div>
        <div
          className={`drop-zone ${fullBody ? 'filled' : ''}`}
          onClick={() => fileInputRefs.current['fullBody']?.click()}
          onDragOver={e => { e.preventDefault(); e.currentTarget.classList.add('dragover'); }}
          onDragLeave={e => e.currentTarget.classList.remove('dragover')}
          onDrop={e => {
            e.preventDefault();
            e.currentTarget.classList.remove('dragover');
            const f = e.dataTransfer.files[0];
            if (f) handleFullBodySelect(f);
          }}
        >
          {fullBodyPreview ? (
            <img src={fullBodyPreview} alt="整体图预览" className="drop-zone-img" />
          ) : (
            <div className="drop-zone-placeholder">
              <span className="drop-zone-icon">☁️</span>
              <span>拖拽或点击上传整体图</span>
              <span className="drop-zone-hint">JPG / PNG，最大 10MB</span>
            </div>
          )}
        </div>
        <input
          ref={el => { fileInputRefs.current['fullBody'] = el; }}
          type="file" accept="image/jpeg,image/png" hidden
          onChange={e => { const f = e.target.files?.[0]; if (f) handleFullBodySelect(f); }}
        />
        {fullBody && (
          <div className="file-confirm">✅ {fullBody.name}</div>
        )}
      </div>

      {/* 右：局部特征图 */}
      <div className="upload-section">
        <div className="section-badge optional">可选</div>
        <div className="section-title">🔬 局部特征图</div>
        <div className="section-desc">口器、触角、尾鳃等鉴定特征</div>
        <div className="detail-slots">
          {DETAIL_SLOTS.map(slot => {
            const file = detailFiles[slot.key];
            const preview = detailPreviews[slot.key];
            return (
              <div key={slot.key} className={`detail-slot ${file ? 'filled' : ''}`}>
                <div className="slot-header">
                  <span>{slot.icon} {slot.label}</span>
                  <span className="slot-hint">{slot.hint}</span>
                  {file && (
                    <button className="slot-remove" onClick={() => removeDetail(slot.key)}>✕</button>
                  )}
                </div>
                <div
                  className="slot-drop"
                  onClick={() => fileInputRefs.current[slot.key]?.click()}
                >
                  {preview ? (
                    <img src={preview} alt={slot.label} className="slot-preview" />
                  ) : (
                    <span className="slot-add">+ 添加</span>
                  )}
                </div>
                <input
                  ref={el => { fileInputRefs.current[slot.key] = el; }}
                  type="file" accept="image/jpeg,image/png" hidden
                  onChange={e => { const f = e.target.files?.[0]; if (f) handleDetailSelect(slot.key, f); }}
                />
              </div>
            );
          })}
        </div>
      </div>

      {/* 底部操作栏 */}
      <div className="analyze-action">
        <button
          className="btn-analyze"
          disabled={!fullBody}
          onClick={handleAnalyze}
        >
          🔬 开始分析
        </button>
        {!fullBody && <span className="analyze-hint">请先上传整体图</span>}
        {fullBody && addedDetailKeys > 0 && (
          <span className="analyze-info">已选 {addedDetailKeys + 1} 张图（1整体 + {addedDetailKeys}局部）</span>
        )}
        {error && <div className="error-banner">{error}</div>}
      </div>
    </div>
  );

  /* ======== 分析中 ======== */
  const renderAnalyzing = () => (
    <div className="analyzing-view">
      <div className="analyzing-spinner"/>
      <h2>分析中...</h2>
      <div className="analyzing-steps">
        <div className="analyzing-step active">
          <span className="step-num">1</span>
          <span>L1 整体图检测 — 定位生物、判定界门纲目</span>
        </div>
        <div className="analyzing-step">
          <span className="step-num">2</span>
          <span>L2 局部特征分析 — 融合多图、判定科属种</span>
        </div>
        <div className="analyzing-step">
          <span className="step-num">3</span>
          <span>拼接完整分类链</span>
        </div>
      </div>
    </div>
  );

  /* ======== 结果界面 ======== */
  const renderResult = () => (
    <div className="result-full">
      {/* 顶栏 */}
      <div className="result-topbar">
        <button className="btn btn-outline" onClick={handleReset}>← 重新分析</button>
        <span className="result-topbar-title">分析结果</span>
      </div>

      <div className="result-grid">
        {/* ===== 左列：整体图 L1 结果 ===== */}
        <div className="result-panel l1-panel">
          <div className="panel-header l1-header">
            <span className="panel-badge l1-badge">L1 粗分类</span>
            <span className="panel-title">整体图分析 — 界·门·纲·目</span>
          </div>

          {/* 检测图片 */}
          {result?.l1_image_with_boxes && (
            <div className="panel-image">
              <img src={`data:image/jpeg;base64,${result.l1_image_with_boxes}`} alt="L1检测结果" />
            </div>
          )}

          {det && (
            <div className="panel-body">
              <div className="l1-species">{det.name_cn}</div>
              <div className="l1-sci">{det.name_scientific || '—'}</div>

              {/* 面包屑 */}
              {organism && (
                <div className="breadcrumb">
                  {buildBreadcrumb(organism.taxonomy).map((t, i, arr) => (
                    <React.Fragment key={i}>
                      <span className="breadcrumb-item">{t}</span>
                      {i < arr.length - 1 && <span className="breadcrumb-arrow">→</span>}
                    </React.Fragment>
                  ))}
                </div>
              )}

              {/* 置信度 */}
              <div className="conf-row">
                <span className="conf-label">相似度</span>
                <div className="conf-bar">
                  <div className="conf-fill" style={{
                    width: `${(det.confidence * 100).toFixed(0)}%`,
                    background: det.confidence >= 0.8 ? '#22c55e' : det.confidence >= 0.5 ? '#f59e0b' : '#ef4444'
                  }} />
                </div>
                <span className="conf-pct">{(det.confidence * 100).toFixed(0)}%</span>
              </div>
              <ConfidenceBadge conf={det.confidence} />

              {/* 查看详情按钮 */}
              <div style={{marginTop:12}}>
                <button className="btn-detail" onClick={() => setPhase('detail')}>
                  📋 查看详情介绍
                </button>
              </div>

              {/* 多目标切换 */}
              {(result?.l1_detections?.length ?? 0) > 1 && (
                <div className="det-switcher">
                  {result!.l1_detections.map((d, i) => (
                    <button
                      key={i}
                      className={`det-switch-btn ${i === selectedL1Idx ? 'active' : ''}`}
                      onClick={() => { setSelectedL1Idx(i); loadOrganism(d.organism_id); }}
                    >
                      {d.name_cn} ({(d.confidence * 100).toFixed(0)}%)
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* ===== 右列：局部图 L2 结果 ===== */}
        <div className="result-panel l2-panel">
          <div className="panel-header l2-header">
            <span className="panel-badge l2-badge">L2 细分类</span>
            <span className="panel-title">局部特征分析 — 科·属·种</span>
          </div>

          {/* 局部图缩略图 */}
          {result?.l2_results && result.l2_results.length > 0 && (
            <div className="detail-thumbs">
              {result.l2_results.map((lr, i) => (
                <div key={i} className="detail-thumb-card">
                  <div className="thumb-label">{lr.part_label}</div>
                  <div className="thumb-status not-ready">
                    {lr.prediction.status === 'not_available' ? '⏳' : '✅'}
                  </div>
                  <div className="thumb-msg">{lr.prediction.message}</div>
                </div>
              ))}
            </div>
          )}

          {/* L2 双模型对比结果 */}
          <div className="panel-body">
            {(!result?.l2_results || result.l2_results.length === 0) ? (
              <div className="l2-empty">
                <div className="l2-empty-icon">🔬</div>
                <p>未上传局部特征图</p>
                <p className="l2-empty-hint">上传口器、触角、尾鳃等特写可鉴定到科属种</p>
              </div>
            ) : (
              <div className="l2-compare">
                {result!.l2_results.map((lr, i) => {
                  const dino = lr.prediction?.dinov2;
                  const bioc = lr.prediction?.bioclip;
                  return (
                    <div className="l2-compare-card" key={i}>
                      <div className="l2-compare-label">{lr.part_label}</div>
                      <div className="l2-compare-row">
                        {/* DINOv2 */}
                        <div className="l2-model-result">
                          <span className="l2-model-tag dinov2-tag">DINOv2</span>
                          {dino ? (
                            dino.status === 'matched' ? (
                              <>
                                <div className="l2-pred-name">{dino.name_cn}</div>
                                <div className="l2-pred-conf">{(dino.confidence * 100).toFixed(0)}%</div>
                              </>
                            ) : (
                              <div className="l2-pred-unknown">{dino.status === 'unknown' ? '未匹配' : dino.message || '错误'}</div>
                            )
                          ) : <div className="l2-pred-unknown">未就绪</div>}
                        </div>
                        {/* BioCLIP */}
                        <div className="l2-model-result">
                          <span className="l2-model-tag bioclip-tag">BioCLIP</span>
                          {bioc ? (
                            bioc.status === 'matched' ? (
                              <>
                                <div className="l2-pred-name">{bioc.name_cn}</div>
                                <div className="l2-pred-conf">{(bioc.confidence * 100).toFixed(0)}%</div>
                              </>
                            ) : (
                              <div className="l2-pred-unknown">
                                {bioc.status === 'not_available' ? '待下载' : bioc.status === 'unknown' ? '未匹配' : '错误'}
                              </div>
                            )
                          ) : <div className="l2-pred-unknown">待下载</div>}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}

            {/* 鉴别特征 */}
            {organism && (
              <div className="features-mini">
                <div className="features-mini-title">🔬 鉴别特征</div>
                {organism.morphology.map((text, i) => (
                  <div className="feature-item" key={i}>
                    <div className="feature-icon" style={{ borderColor: FEATURE_COLORS[i], color: FEATURE_COLORS[i] }}>
                      {FEATURE_ICONS[i]}
                    </div>
                    <div className="feature-text">
                      <span className="feature-label">{FEATURE_LABELS[i]}</span>
                      <span>{text}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ===== 底部：完整分类链拼接 ===== */}
      {organism && det && (
        <div className="full-chain">
          <div className="chain-title">📋 完整分类链</div>
          <div className="chain-content">
            {buildBreadcrumb(organism.taxonomy).map((t, i, arr) => (
              <React.Fragment key={i}>
                <span className="chain-item">{t}</span>
                {i < arr.length - 1 && <span className="chain-arrow">→</span>}
              </React.Fragment>
            ))}
            {/* L2 未启用时显示占位 */}
            <span className="chain-arrow" style={{ opacity: 0.4 }}>→</span>
            <span className="chain-item chain-pending">科·属·种（待L2补全）</span>
          </div>
        </div>
      )}
    </div>
  );

  /* ======== 详情页 ======== */
  const renderDetail = () => {
    if (!organism) return null;
    const t = organism.taxonomy;
    const breadcrumb = buildBreadcrumb(t);

    return (
      <div className="detail-page">
        <button className="btn btn-outline" onClick={() => setPhase('result')} style={{marginBottom:16}}>
          ← 返回分析结果
        </button>

        {/* 标题 */}
        <div className="detail-title-wrap">
          <div className="detail-title-decoration">
            <span className="line" />
            <div className="detail-title">{organism.name_cn}（{organism.name_scientific}）详情介绍</div>
            <span className="line" />
          </div>
        </div>

        {/* 三列网格 */}
        <div className="detail-grid">
          {/* 分类信息 */}
          <div className="detail-card">
            <div className="detail-card-title">📊 分类信息</div>
            <div className="taxonomy-img">🦀</div>
            <div className="taxonomy-levels">
              {breadcrumb.map((lv, i) => (
                <span className="taxonomy-level" key={i}>
                  {['界','门','纲','目','科','属','种'][i] || ''}: {lv}
                </span>
              ))}
            </div>
          </div>

          {/* 分布与环境 */}
          <div className="detail-card">
            <div className="detail-card-title">🌍 分布与环境</div>
            <div className="distribution-map">🗺️</div>
            <div className="distribution-text">{organism.distribution_text}</div>
            <div className="habitat-tags">
              {organism.habitat_tags.map((tag, i) => (
                <span className="habitat-tag" key={i}>📍 {tag}</span>
              ))}
            </div>
            <div style={{fontSize:'.85rem',fontWeight:600,color:'#64748b',marginBottom:6,marginTop:10}}>生活习性</div>
            <ul className="habits-list">
              {organism.habits.map((h, i) => <li key={i}>{h}</li>)}
            </ul>
          </div>

          {/* 形态与危害 */}
          <div className="detail-card">
            <div className="detail-card-title">🔬 形态与危害</div>
            <div style={{fontSize:'.85rem',fontWeight:600,color:'#64748b',marginBottom:6}}>形态特征</div>
            <ul className="morph-list">
              {organism.morphology.map((m, i) => <li key={i}>{m}</li>)}
            </ul>
            <div style={{fontSize:'.85rem',fontWeight:600,color:'#64748b',marginTop:14,marginBottom:8}}>危害 / 指示意义</div>
            <div className="harm-list">
              {organism.harm.map((h, i) => (
                <div className="harm-item" key={i}>
                  <span className="harm-icon">{h.icon}</span>
                  <span>{h.text}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  };

  /* ======== 主渲染 ======== */
  return (
    <div className="app">
      <header className="app-header">
        <div style={{ display: 'flex', alignItems: 'baseline', gap: 10 }}>
          <h1>🦀 底栖生物智能识别</h1>
          <span className="app-subtitle">淡水底栖动物多模态辅助鉴定系统</span>
        </div>
      </header>
      <main className="app-main">
        {phase === 'upload' && renderUpload()}
        {phase === 'analyzing' && renderAnalyzing()}
        {phase === 'result' && renderResult()}
        {phase === 'detail' && renderDetail()}
      </main>
    </div>
  );
}
