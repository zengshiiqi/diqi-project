import { useState, useEffect } from 'react';
import axios from 'axios';
import { OrganismDetail } from '../types';

interface UseOrganismReturn {
  organism: OrganismDetail | null;
  loading: boolean;
  error: string | null;
}

export function useOrganism(organismId: string | null): UseOrganismReturn {
  const [organism, setOrganism] = useState<OrganismDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!organismId) { setOrganism(null); return; }
    let cancelled = false;
    setLoading(true);
    setError(null);
    axios.get<OrganismDetail>(`/api/organisms/${organismId}`)
      .then(res => { if (!cancelled) setOrganism(res.data); })
      .catch(err => { if (!cancelled) setError(err.response?.data?.detail || '获取详情失败'); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [organismId]);

  return { organism, loading, error };
}
