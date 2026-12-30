import { useCallback, useEffect, useState } from "react";
import { getJson } from "./api";

export interface Polled<T> {
  data: T | undefined;
  failed: boolean;
  refresh: () => void;
}

/** Fetch a path, then again every intervalMs; null fetches it once. */
export function usePolling<T>(
  path: string,
  intervalMs: number | null,
): Polled<T> {
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    const load = () => {
      getJson<T>(path).then(
        (value) => {
          if (!active) return;
          setData(value);
          setFailed(false);
        },
        () => {
          if (active) setFailed(true);
        },
      );
    };
    load();
    const timer =
      intervalMs === null ? undefined : setInterval(load, intervalMs);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [path, intervalMs, version]);

  const refresh = useCallback(() => {
    setVersion((current) => current + 1);
  }, []);

  return { data, failed, refresh };
}
