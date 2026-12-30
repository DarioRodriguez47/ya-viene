import { useEffect, useState } from "react";

/**
 * Says whether a block is short enough to stay on top: at most a third of the window.
 * While it is pinned, focused elements scroll to below it.
 */
export function useStickyRoom() {
  const [block, ref] = useState<HTMLElement | null>(null);

  useEffect(() => {
    if (!block || typeof ResizeObserver === "undefined") return;
    const page = document.documentElement;
    const measure = () => {
      block.toggleAttribute("data-fits", block.offsetHeight <= window.innerHeight / 3);
      const pinned = getComputedStyle(block).position === "sticky";
      page.style.scrollPaddingTop = pinned ? `${block.offsetHeight}px` : "";
    };
    const observer = new ResizeObserver(measure);
    observer.observe(block);
    window.addEventListener("resize", measure);
    return () => {
      observer.disconnect();
      window.removeEventListener("resize", measure);
      page.style.scrollPaddingTop = "";
    };
  }, [block]);

  return ref;
}
