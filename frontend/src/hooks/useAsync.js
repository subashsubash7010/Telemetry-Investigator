import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Runs an async function when `deps` change and tracks loading/error state.
 * Pass `enabled=false` to skip. Stale responses are ignored.
 */
export function useAsync(fn, deps = [], enabled = true) {
  const [state, setState] = useState({ data: null, loading: enabled, error: null });
  const counter = useRef(0);

  const run = useCallback(() => {
    const id = ++counter.current;
    setState((s) => ({ ...s, loading: true, error: null }));
    Promise.resolve()
      .then(fn)
      .then((data) => {
        if (id === counter.current) setState({ data, loading: false, error: null });
      })
      .catch((error) => {
        if (id === counter.current) setState({ data: null, loading: false, error });
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  useEffect(() => {
    if (enabled) run();
    else setState({ data: null, loading: false, error: null });
    return () => {
      counter.current += 1;
    };
  }, [run, enabled]);

  return { ...state, reload: run };
}
