import React, { useCallback, useRef, useState } from 'react';

interface Props {
  onFileSelected: (file: File) => void;
  disabled: boolean;
}

const ALLOWED = ['image/jpeg', 'image/png'];
const MAX_SIZE = 10 * 1024 * 1024;

export default function UploadZone({ onFileSelected, disabled }: Props) {
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const [fileName, setFileName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validateAndSet = useCallback((file: File) => {
    setError(null);
    if (!ALLOWED.includes(file.type)) { setError('仅支持 JPG/PNG 格式图片'); return; }
    if (file.size > MAX_SIZE) { setError('文件大小不能超过 10MB'); return; }
    setFileName(file.name);
    setPreview(URL.createObjectURL(file));
    onFileSelected(file);
  }, [onFileSelected]);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) validateAndSet(file);
  }, [validateAndSet]);

  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) validateAndSet(file);
  }, [validateAndSet]);

  return (
    <div className="upload-zone-container">
      <div
        className={`upload-zone ${dragOver ? 'drag-over' : ''} ${disabled ? 'disabled' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !disabled && inputRef.current?.click()}
      >
        {preview ? (
          <img src={preview} alt="预览" className="upload-preview" />
        ) : (
          <div className="upload-placeholder">
            <div className="upload-icon">📁</div>
            <p className="upload-text">拖拽图片到这里，或点击选择文件</p>
            <p className="upload-hint">支持 JPG/PNG，单张 ≤ 10MB</p>
          </div>
        )}
        <input ref={inputRef} type="file" accept="image/jpeg,image/png" onChange={handleChange} hidden />
      </div>
      {fileName && <p className="upload-filename">{fileName}</p>}
      {error && <p className="upload-error">{error}</p>}
    </div>
  );
}
