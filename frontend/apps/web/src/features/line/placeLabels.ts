/** Where the names of the map go, in pixels of the panel, so that none covers another. */
import type { Point } from "./projection";
import { textWidth, wrapLabel } from "./routeLabels";
import type { Box, Size } from "./view";

export const FONT_SIZE = 14;
export const LINE_HEIGHT = 16;
const GAP = 13;
const PADDING = 6;
const EDGE = 6;

export interface LabelRequest {
  readonly id: string;
  readonly name: string;
  readonly at: Point;
  /** Where the lines sit: above the point, below it or around it. */
  readonly grows: "up" | "down" | "both";
  readonly chosen?: boolean;
  /** Written even over another one. */
  readonly required?: boolean;
}

export interface PlacedLabel extends LabelRequest {
  readonly lines: readonly string[];
  readonly x: number;
  readonly firstY: number;
  readonly anchor: "start" | "end";
  readonly box: Box;
}

/** Beside its point, on one side of it. */
function beside(request: LabelRequest, side: 1 | -1, panel: Size): PlacedLabel {
  const { at, name, grows } = request;
  const room = (side === 1 ? panel.width - at.x : at.x) - GAP - PADDING - EDGE;
  const lines = wrapLabel(name, room, FONT_SIZE);
  const x = at.x + side * GAP;
  const extra = (lines.length - 1) * LINE_HEIGHT;
  const firstY = at.y - { up: extra, down: 0, both: extra / 2 }[grows];
  const width = Math.max(...lines.map((line) => textWidth(line, FONT_SIZE))) + 2 * PADDING;
  const left = side === 1 ? x - PADDING : x + PADDING - width;
  const top = firstY - LINE_HEIGHT / 2 - PADDING / 2;
  const box = { left, top, right: left + width, bottom: top + lines.length * LINE_HEIGHT + PADDING };
  return { ...request, lines, x, firstY, anchor: side === 1 ? "start" : "end", box };
}

const overlaps = (a: Box, b: Box) =>
  a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;

const inside = ({ left, right }: Box, panel: Size) => left >= 0 && right <= panel.width;

/** The first request wins a place; `taken` holds what else is written on the panel. */
export function placeLabels(
  requests: readonly LabelRequest[],
  panel: Size,
  taken: readonly Box[] = [],
): PlacedLabel[] {
  const placed: PlacedLabel[] = [];
  const free = (box: Box) =>
    ![...taken, ...placed.map((label) => label.box)].some((other) => overlaps(box, other));
  for (const request of requests) {
    // The side with more room first.
    const side = request.at.x > panel.width / 2 ? -1 : 1;
    const options = [beside(request, side, panel), beside(request, side === 1 ? -1 : 1, panel)];
    const fit =
      options.find((label) => inside(label.box, panel) && free(label.box)) ??
      (request.required ? options[0] : undefined);
    if (fit) placed.push(fit);
  }
  return placed;
}
