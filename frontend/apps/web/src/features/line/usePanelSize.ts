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
      const rootPixels = Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
      // A larger text also grows the header above the panel, so the observer sees the change.
      const textScale = rootPixels > 0 ? rootPixels / 16 : 1;
      if (width > 0 && height > 0) {
        setSize((last) =>
          last.width === width && last.height === height && last.textScale === textScale
            ? last
            : { width, height, textScale },
        );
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
