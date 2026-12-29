import { useEffect, type RefObject } from "react";

/** Scrolls only the thread, never the page, so the arrivals above it stay put. */
export function useKeepVisible(scroller: RefObject<HTMLElement | null>, selectedId: string | null) {
  useEffect(() => {
    const container = scroller.current;
    const row = container?.querySelector<HTMLElement>("input:checked")?.parentElement;
    if (!container || !row) return;
    const outer = container.getBoundingClientRect();
    const inner = row.getBoundingClientRect();
    if (inner.top >= outer.top && inner.bottom <= outer.bottom) return;
    container.scrollBy({ top: inner.top - outer.top - outer.height / 2 });
  }, [scroller, selectedId]);
}
