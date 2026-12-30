import { useLayoutEffect, useState, type RefObject } from "react";
import type { Size } from "./view";

/** Until the panel is measured, and where nothing can be measured. */
const DEFAULT_SIZE: Size = { width: 400, height: 600 };

export function usePanelSize(panel: RefObject<HTMLElement | null>): Size {
  const [size, setSize] = useState(DEFAULT_SIZE);
  useLayoutEffect(() => {
    const element = panel.current;
    if (!element) return;
    const measure = () => {
      const { width, height } = element.getBoundingClientRect();
      if (width > 0 && height > 0) {
        setSize((last) => (last.width === width && last.height === height ? last : { width, height }));
      }
    };
    measure();
    if (typeof ResizeObserver === "undefined") return;
    const observer = new ResizeObserver(measure);
    observer.observe(element);
    return () => observer.disconnect();
  }, [panel]);
  return size;
}
