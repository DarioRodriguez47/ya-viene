import { useEffect, useState } from "react";
import { blend, type View } from "./view";

const GLIDE_MS = 350;

/** Where nothing says motion is welcome, the view changes at once. */
const reducedMotion = () => window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? true;

const same = (a: View, b: View) => a.x === b.x && a.y === b.y && a.width === b.width;

/** The view to draw: the target itself, or on the way to it when `glide` asks for a movement. */
export function useGlide(target: View, glide: boolean): View {
  const moving = glide && !reducedMotion();
  const [shown, setShown] = useState(target);
  if (!moving && !same(shown, target)) setShown(target);
  const { x, y, width } = target;

  useEffect(() => {
    if (!moving) return;
    const started = performance.now();
    let from: View | undefined;
    let request = requestAnimationFrame(function step(now) {
      const time = Math.min(Math.max((now - started) / GLIDE_MS, 0), 1);
      const eased = 1 - (1 - time) ** 3;
      setShown((current) => {
        from ??= current;
        return time < 1 ? blend(from, { x, y, width }, eased) : { x, y, width };
      });
      if (time < 1) request = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(request);
  }, [moving, x, y, width]);

  return moving ? shown : target;
}
