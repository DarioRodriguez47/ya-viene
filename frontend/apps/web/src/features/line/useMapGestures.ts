/** Drag, pinch and wheel over the map. What the map cannot use is left for scrolling the page. */
import { useEffect, useRef, type RefObject } from "react";
import type { Point } from "./projection";

interface Gestures {
  /** With the whole line on screen, one finger and the wheel downwards belong to the page. */
  readonly whole: boolean;
  panBy(dx: number, dy: number): void;
  zoomBy(factor: number, at: Point): void;
}

/** Zoom per pixel of wheel, and the most one event counts: a notch comes a quarter closer. */
const WHEEL_RATE = 0.0025;
const WHEEL_STEP = 100;
const LINE_PIXELS = 16;

const distance = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);
const middle = (a: Point, b: Point) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

export function useMapGestures(panel: RefObject<HTMLElement | null>, gestures: Gestures) {
  const latest = useRef(gestures);
  useEffect(() => {
    latest.current = gestures;
  });

  useEffect(() => {
    const element = panel.current;
    if (!element) return;
    const pointers = new Map<number, Point>();
    const inPanel = ({ clientX, clientY }: MouseEvent): Point => {
      const box = element.getBoundingClientRect();
      return { x: clientX - box.left, y: clientY - box.top };
    };

    const wheel = (event: WheelEvent) => {
      // A trackpad pinch arrives as Ctrl + wheel. With the whole line there is nothing left to
      // zoom out to, so a plain wheel downwards scrolls the page and never gets trapped here.
      if (latest.current.whole && event.deltaY > 0 && !event.ctrlKey && !event.metaKey) return;
      event.preventDefault();
      const delta = event.deltaY * (event.deltaMode === 1 ? LINE_PIXELS : 1);
      const step = Math.min(Math.max(delta, -WHEEL_STEP), WHEEL_STEP);
      latest.current.zoomBy(Math.exp(-step * WHEEL_RATE), inPanel(event));
    };
    const down = (event: PointerEvent) => {
      if (event.button !== 0) return;
      pointers.set(event.pointerId, inPanel(event));
      element.setPointerCapture?.(event.pointerId);
    };
    const move = (event: PointerEvent) => {
      const before = pointers.get(event.pointerId);
      if (!before) return;
      const now = inPanel(event);
      const [other] = [...pointers].filter(([id]) => id !== event.pointerId);
      pointers.set(event.pointerId, now);
      if (other) {
        const spread = distance(before, other[1]);
        const from = middle(before, other[1]);
        const to = middle(now, other[1]);
        latest.current.panBy(to.x - from.x, to.y - from.y);
        if (spread > 0) latest.current.zoomBy(distance(now, other[1]) / spread, to);
      } else if (event.pointerType !== "touch" || !latest.current.whole) {
        latest.current.panBy(now.x - before.x, now.y - before.y);
      }
    };
    const up = (event: PointerEvent) => pointers.delete(event.pointerId);
    // Two fingers are always the map's, even where one scrolls the page.
    const touch = (event: TouchEvent) => {
      if (event.touches.length > 1 && event.cancelable) event.preventDefault();
    };

    element.addEventListener("wheel", wheel, { passive: false });
    element.addEventListener("touchmove", touch, { passive: false });
    element.addEventListener("pointerdown", down);
    element.addEventListener("pointermove", move);
    element.addEventListener("pointerup", up);
    element.addEventListener("pointercancel", up);
    return () => {
      element.removeEventListener("wheel", wheel);
      element.removeEventListener("touchmove", touch);
      element.removeEventListener("pointerdown", down);
      element.removeEventListener("pointermove", move);
      element.removeEventListener("pointerup", up);
      element.removeEventListener("pointercancel", up);
    };
  }, [panel]);
}
