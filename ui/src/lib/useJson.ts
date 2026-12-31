import { useEffect, useState } from 'react';

export interface JsonState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
}

/** GET a JSON document from the API (proxied by Vite or nginx-free preview). */
export function useJson<T>(url: string): JsonState<T> {
  const [state, setState] = useState<JsonState<T>>({ data: null, error: null, loading: true });
  useEffect(() => {
    let alive = true;
    setState({ data: null, error: null, loading: true });
    fetch(url, { headers: { Accept: 'application/json' } })
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        return (await res.json()) as T;
      })
      .then((data) => alive && setState({ data, error: null, loading: false }))
      .catch((err: unknown) => {
        if (alive) setState({ data: null, error: err instanceof Error ? err.message : 'request failed', loading: false });
      });
    return () => {
      alive = false;
    };
  }, [url]);
  return state;
}
