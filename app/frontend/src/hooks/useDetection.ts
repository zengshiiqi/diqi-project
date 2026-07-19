import { useState, useCallback } from 'react';
import axios from 'axios';
import { DetectResponse } from '../types';

interface UseDetectionReturn {
  detect: (file: File) => Promise<DetectResponse>;
  loading: boolean;
  error: string | null;
  result: DetectResponse | null;
  reset: () => void;
}

export function useDetection(): UseDetectionReturn {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DetectResponse | null>(null);

  const detect = useCallback(async (file: File): Promise<DetectResponse> => {
    setLoading(true);
    setError(null);
    setResult(null);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const response = await axios.post<DetectResponse>('/api/detect', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 30000,
      });
      setResult(response.data);
      return response.data;
    } catch (err: any) {
      let message = '识别失败，请重试';
      if (err.response) {
        const status = err.response.status;
        if (status === 400) message = '文件格式不支持，请上传 JPG/PNG 图片';
        else if (status === 413) message = '文件过大，请选择小于 10MB 的图片';
        else if (status === 503) message = '检测模型未就绪';
        else message = err.response.data?.detail || message;
      } else if (err.code === 'ECONNABORTED') {
        message = '请求超时（30秒），请重试';
      }
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback(() => { setResult(null); setError(null); }, []);

  return { detect, loading, error, result, reset };
}
