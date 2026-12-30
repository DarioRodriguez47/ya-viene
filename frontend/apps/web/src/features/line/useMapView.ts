/** Which part of the map is shown, and who last decided it: the chosen stop or the person. */
import { useCallback, useState } from "react";
import type { MapStop } from "./mapModel";
import type { Point } from "./projection";
import { useGlide } from "./useGlide";
import { fitLine, focusOn, isWholeLine, limit, pan, zoom, type Frame, type View } from "./view";

interface State {
  /** Line and direction; a change goes back to the whole line. */
  readonly route: string;
  readonly stop: string | null;
  /** Null is the whole line, which then follows the size of the panel. */
  readonly view: View | null;
  readonly glide: boolean;
}

const resolve = (view: View | null, frame: Frame) => (view ? limit(view, frame) : fitLine(frame));

export function useMapView(route: string, frame: Frame, selected: MapStop | undefined) {
  const stop = selected?.id ?? null;
  // Opening the page shows the whole line, even with a stop already in the address.
  const [state, setState] = useState<State>({ route, stop, view: null, glide: false });
  if (state.route !== route) setState({ route, stop, view: null, glide: false });
  else if (state.stop !== stop) {
    // Only another choice moves the map again, so it never takes back what a hand moved.
    const view = selected ? focusOn(selected.at, frame) : state.view;
    setState({ route, stop, view, glide: true });
  }

  const target = resolve(state.view, frame);
  const whole = isWholeLine(target, frame);
  // The minor streets are asked for the first time the map comes close, and then stay.
  const [cameClose, setCameClose] = useState(false);
  if (!whole && !cameClose) setCameClose(true);

  const zoomBy = useCallback(
    (factor: number, at?: Point, glide = false) =>
      setState((last) => {
        const next = zoom(resolve(last.view, frame), factor, frame, at);
        return { ...last, view: factor < 1 && isWholeLine(next, frame) ? null : next, glide };
      }),
    [frame],
  );
  const panBy = useCallback(
    (dx: number, dy: number) =>
      setState((last) => ({
        ...last,
        view: pan(resolve(last.view, frame), dx, dy, frame),
        glide: false,
      })),
    [frame],
  );
  const showLine = useCallback(() => setState((last) => ({ ...last, view: null, glide: true })), []);

  return { view: useGlide(target, state.glide), whole, cameClose, zoomBy, panBy, showLine };
}
