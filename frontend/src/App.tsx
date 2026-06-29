import React, { useState, useCallback, useEffect } from 'react';
import { AppView } from './types';
import UploadZone from './components/UploadZone';
import ImageCanvas from './components/ImageCanvas';
import DetectionList from './components/DetectionList';
import OrganismCard from './components/OrganismCard';
import { useDetection } from './hooks/useDetection';
import { useOrganism } from './hooks/useOrganism';

export default function App() {
  const [view, setView] = useState<AppView>('upload');
  const [imageUrl, setImageUrl] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [detectionIndex, setDetectionIndex] = useState(0);

  const { detect, loading, error, result, reset: resetDetection } = useDetection();
  const { organism, loading: detailLoading } = useOrganism(selectedId);

  const handleFileSelected = useCallback((file: File) => {
    setSelectedFile(file);
    setImageUrl(URL.createObjectURL(file));
  }, []);

  const handleStartDetect = useCallback(async () => {
    if (!selectedFile) return;
    try {
      const r = await detect(selectedFile);
      setView('result');
      if (r.detections.length > 0) {
        setSelectedId(r.detections[0].organism_id);
        setDetectionIndex(0);
      }
    } catch { /* error handled in hook */ }
  }, [selectedFile, detect]);

  const handleBack = useCallback(() => {
    setView('upload');
    resetDetection();
    setSelectedId(null);
    setHoveredId(null);
  }, [resetDetection]);

  useEffect(() => {
    if (view !== 'result' || !result || result.detections.length === 0) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        const dir = e.key === 'ArrowRight' ? 1 : -1;
        const newIdx = (detectionIndex + dir + result.detections.length) % result.detections.length;
        setDetectionIndex(newIdx);
        setSelectedId(result.detections[newIdx].organism_id);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [view, result, detectionIndex]);

  return (
    <div className="app">
      <header className="app-header">
        <h1>🦀 底栖生物智能识别系统</h1>
        <span className="app-subtitle">Benthic Organism Identifier</span>
      </header>

      <main className="app-main">
        {view === 'upload' && (
          <div className="upload-view">
            <UploadZone onFileSelected={handleFileSelected} disabled={loading} />
            {selectedFile && (
              <button className="btn-detect" onClick={handleStartDetect} disabled={loading}>
                {loading ? <><span className="spinner" />识别中...</> : '🔬 开始识别'}
              </button>
            )}
            {error && <div className="error-banner">{error}</div>}
          </div>
        )}

        {view === 'result' && result && (
          <div className="result-view">
            <div className="result-toolbar">
              <button className="btn-back" onClick={handleBack}>← 返回上传</button>
              <span className="result-summary">识别到 <strong>{result.detections.length}</strong> 种生物</span>
              {result.detections.length > 1 && <span className="result-hint">按 ← → 键切换选中生物</span>}
            </div>
            <div className="result-content">
              <div className="result-left">
                <ImageCanvas imageUrl={imageUrl} detections={result.detections} selectedId={selectedId} hoveredId={hoveredId} onSelect={setSelectedId} onHover={setHoveredId} />
              </div>
              <div className="result-right">
                <DetectionList detections={result.detections} selectedId={selectedId} hoveredId={hoveredId} onSelect={(id) => { setSelectedId(id); const idx = result.detections.findIndex(d => d.organism_id === id); if (idx >= 0) setDetectionIndex(idx); }} onHover={setHoveredId} />
                <OrganismCard organism={organism} loading={detailLoading} />
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
