import { useCallback, useEffect, useRef, useState } from "react";

interface PollState<T> {
  data: T | null;
  error: string | null;
  loading: boolean;
}

/**
 * Poll an async fetcher on an interval. Keeps the last good data on error so
 * the UI doesn't flash empty when the backend is briefly unavailable.
 */
export function usePoll<T>(
  fetcher: () => Promise<T>,
  intervalMs = 5000
): PollState<T> {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const fetcherRef = useRef(fetcher);
  fetcherRef.current = fetcher;

  const tick = useCallback(async () => {
    try {
      const next = await fetcherRef.current();
      setData(next);
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "request failed");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    void tick();
    const id = setInterval(() => {
      if (active) void tick();
    }, intervalMs);
    return () => {
      active = false;
      clearInterval(id);
    };
  }, [tick, intervalMs]);

  return { data, error, loading };
}
