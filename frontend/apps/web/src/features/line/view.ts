/** What part of the drawing the panel shows. Pure: the drawing's units in, a `viewBox` out. */
import type { Point } from "./projection";

/** The centre of what is shown and how much of the drawing it spans across. */
export interface View {
  readonly x: number;
  readonly y: number;
  readonly width: number;
}

export interface Box {
  readonly left: number;
  readonly top: number;
  readonly right: number;
  readonly bottom: number;
}

export interface Size {
  readonly width: number;
  readonly height: number;
  /** How much larger than usual the page's text is; names grow with it. */
  readonly textScale?: number;
}

export interface Frame {
  /** The panel on screen, in CSS pixels. */
  readonly panel: Size;
  /** What the whole-line view has to show. */
  readonly line: Box;
  /** What has streets drawn; the view never leaves it. */
  readonly area: Box;
  readonly unitsPerMeter: number;
}

export const CLOSEST_METERS = 600;
export const FOCUS_METERS = 1_500;
/** Room around the whole line for its labels and for the words of the compass, in pixels. */
const PAD_X = 24;
const PAD_Y = 44;

const between = (value: number, low: number, high: number) => Math.min(Math.max(value, low), high);

export const unitsPerPixel = (view: View, { panel }: Frame) => view.width / panel.width;

const heightOf = (view: View, { panel }: Frame) => (view.width * panel.height) / panel.width;

/** The widest view that still has streets everywhere. */
const widestInArea = ({ area, panel }: Frame) =>
  Math.min(area.right - area.left, ((area.bottom - area.top) * panel.width) / panel.height);

export function wholeWidth(frame: Frame): number {
  const { line, panel } = frame;
  const scale = Math.min(
    Math.max(panel.width - 2 * PAD_X, 1) / Math.max(line.right - line.left, 1),
    Math.max(panel.height - 2 * PAD_Y, 1) / Math.max(line.bottom - line.top, 1),
  );
  return Math.min(panel.width / scale, widestInArea(frame));
}

/** Brings a view back inside the two zoom limits and the drawn area. */
export function limit(view: View, frame: Frame): View {
  const widest = wholeWidth(frame);
  const width = between(view.width, Math.min(CLOSEST_METERS * frame.unitsPerMeter, widest), widest);
  const halfWidth = width / 2;
  const halfHeight = heightOf({ ...view, width }, frame) / 2;
  return {
    width,
    x: between(view.x, frame.area.left + halfWidth, frame.area.right - halfWidth),
    y: between(view.y, frame.area.top + halfHeight, frame.area.bottom - halfHeight),
  };
}

export function fitLine(frame: Frame): View {
  const { line } = frame;
  return limit(
    { x: (line.left + line.right) / 2, y: (line.top + line.bottom) / 2, width: wholeWidth(frame) },
    frame,
  );
}

export const isWholeLine = (view: View, frame: Frame) => view.width >= wholeWidth(frame) * 0.999;

export const focusOn = (point: Point, frame: Frame): View =>
  limit({ x: point.x, y: point.y, width: FOCUS_METERS * frame.unitsPerMeter }, frame);

/** The drawing's point under a pixel of the panel. */
export function toDrawing(view: View, pixel: Point, frame: Frame): Point {
  const unit = unitsPerPixel(view, frame);
  return {
    x: view.x + (pixel.x - frame.panel.width / 2) * unit,
    y: view.y + (pixel.y - frame.panel.height / 2) * unit,
  };
}

export function toPanel(view: View, point: Point, frame: Frame): Point {
  const unit = unitsPerPixel(view, frame);
  return {
    x: (point.x - view.x) / unit + frame.panel.width / 2,
    y: (point.y - view.y) / unit + frame.panel.height / 2,
  };
}

/** `factor` above 1 comes closer. What is under `pixel` stays there, as far as the limits allow. */
export function zoom(view: View, factor: number, frame: Frame, pixel?: Point): View {
  const { width } = limit({ ...view, width: view.width / factor }, frame);
  const centre = { x: frame.panel.width / 2, y: frame.panel.height / 2 };
  const at = pixel ?? centre;
  const anchor = toDrawing(view, at, frame);
  const unit = width / frame.panel.width;
  return limit(
    { width, x: anchor.x - (at.x - centre.x) * unit, y: anchor.y - (at.y - centre.y) * unit },
    frame,
  );
}

/** Moves the drawing with the hand: by so many pixels of the panel. */
export function pan(view: View, dx: number, dy: number, frame: Frame): View {
  const unit = unitsPerPixel(view, frame);
  return limit({ ...view, x: view.x - dx * unit, y: view.y - dy * unit }, frame);
}

export function viewBox(view: View, frame: Frame): string {
  const height = heightOf(view, frame);
  return `${view.x - view.width / 2} ${view.y - height / 2} ${view.width} ${height}`;
}

/** Part of the way between two views; the width goes by ratio, so zooming looks even. */
export function blend(from: View, to: View, share: number): View {
  return {
    x: from.x + (to.x - from.x) * share,
    y: from.y + (to.y - from.y) * share,
    width: from.width * (to.width / from.width) ** share,
  };
}

export interface Shift {
  readonly x: number;
  readonly y: number;
  readonly scale: number;
}

/** How to move a picture painted for `painted`, in pixels around its centre, to show `view`. */
export function backdropShift(painted: View, view: View, frame: Frame): Shift {
  const unit = unitsPerPixel(view, frame);
  return {
    x: (painted.x - view.x) / unit,
    y: (painted.y - view.y) / unit,
    scale: painted.width / view.width,
  };
}

/** Whether a picture twice the panel still covers it, without being stretched past reading. */
export function coversPanel({ x, y, scale }: Shift, { panel }: Frame): boolean {
  const spareX = ((2 * scale - 1) * panel.width) / 2;
  const spareY = ((2 * scale - 1) * panel.height) / 2;
  return scale <= 4 && Math.abs(x) <= spareX && Math.abs(y) <= spareY;
}
