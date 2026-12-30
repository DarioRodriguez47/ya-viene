/** Arrows look that way, + and − zoom, 0 shows the whole line. */
export const ZOOM_STEP = 1.6;
const PAN_STEP = 60;

interface Moves {
  panBy(dx: number, dy: number): void;
  zoomBy(factor: number): void;
  showLine(): void;
}

/** Says whether the key was one of the map's. */
export function mapKey(key: string, { panBy, zoomBy, showLine }: Moves): boolean {
  const actions: Record<string, () => void> = {
    // The drawing moves against the arrow, so the view goes with it.
    ArrowLeft: () => panBy(PAN_STEP, 0),
    ArrowRight: () => panBy(-PAN_STEP, 0),
    ArrowUp: () => panBy(0, PAN_STEP),
    ArrowDown: () => panBy(0, -PAN_STEP),
    "+": () => zoomBy(ZOOM_STEP),
    "=": () => zoomBy(ZOOM_STEP),
    "-": () => zoomBy(1 / ZOOM_STEP),
    "−": () => zoomBy(1 / ZOOM_STEP),
    "0": showLine,
  };
  const action = actions[key];
  action?.();
  return action !== undefined;
}
