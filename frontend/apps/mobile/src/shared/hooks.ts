import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { AppState } from "react-native";
import type { Cached } from "./catalog";
import type { FeedState } from "./feeds";
import { useServices } from "./services";

const TICK_MS = 1_000;

function subscribeAppState(listener: () => void) {
  const subscription = AppState.addEventListener("change", listener);
  return () => subscription.remove();
}

export const useAppActive = (): boolean =>
  useSyncExternalStore(subscribeAppState, () => AppState.currentState !== "background");

/** Phone time, refreshed every second and at once when the app comes back. */
export function useNow(): number {
  const { now } = useServices();
  const active = useAppActive();
  const [time, setTime] = useState(now);

  useEffect(() => {
    if (!active) return;
    const tick = () => setTime(now());
    tick();
    const timer = setInterval(tick, TICK_MS);
    return () => clearInterval(timer);
  }, [active, now]);

  return time;
}

/** A line's data; the connection is open only while the screen is visible and the app in front. */
export function useLineFeed(lineId: string, visible: boolean): FeedState {
  const { feeds } = useServices();
  const feed = feeds.get(lineId);
  const active = useAppActive();

  useEffect(() => {
    if (!visible || !active) return;
    return feed.watch();
  }, [feed, visible, active]);

  return useSyncExternalStore(feed.subscribe, feed.getSnapshot);
}

export interface Resource<T> {
  readonly value: T | null;
  /** The server could not be reached; `value` is whatever the phone remembered. */
  readonly failed: boolean;
  retry(): void;
}

/** Shows what the phone remembers at once, then what the server says now. */
export function useCached<T>(key: string, source: () => Cached<T>): Resource<T> {
  const [result, setResult] = useState<{ key: string; value: T | null; failed: boolean }>({
    key,
    value: null,
    failed: false,
  });
  const [attempt, setAttempt] = useState(0);
  const active = useAppActive();
  const retry = useCallback(() => setAttempt((previous) => previous + 1), []);

  useEffect(() => {
    if (!active) return;
    let cancelled = false;
    const resource = source();
    const publish = (value: T | null, failed: boolean) => {
      if (!cancelled) setResult({ key, value, failed });
    };
    const load = async () => {
      const remembered = await resource.cached();
      if (remembered !== null) publish(remembered, false);
      try {
        publish(await resource.refresh(), false);
      } catch {
        publish(remembered, true);
      }
    };
    void load();
    return () => {
      cancelled = true;
    };
    // `source` is a new function on every render; `key` says when it means something else.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, attempt, active]);

  const current = result.key === key ? result : { value: null, failed: false };
  return { value: current.value, failed: current.failed, retry };
}
