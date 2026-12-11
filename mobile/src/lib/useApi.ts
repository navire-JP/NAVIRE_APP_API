import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Chargement simple d'une ressource : data / error / loading, et refresh()
 * pour le tirer-pour-rafraîchir. `deps` relance la requête.
 */
export function useApi<T>(fetcher: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const alive = useRef(true);
  const fetchRef = useRef(fetcher);
  fetchRef.current = fetcher;

  const run = useCallback(async (mode: 'load' | 'refresh') => {
    if (mode === 'load') setLoading(true); else setRefreshing(true);
    try {
      const d = await fetchRef.current();
      if (alive.current) { setData(d); setError(null); }
    } catch (e: any) {
      if (alive.current) setError(e?.message || 'Erreur de chargement.');
    } finally {
      if (alive.current) { setLoading(false); setRefreshing(false); }
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    run('load');
    return () => { alive.current = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  const refresh = useCallback(() => run('refresh'), [run]);
  const reload = useCallback(() => run('load'), [run]);
  return { data, setData, error, loading, refreshing, refresh, reload };
}
