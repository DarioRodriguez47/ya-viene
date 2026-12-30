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
  readonly fontSize: number;
  readonly lineHeight: number;
}

/** Beside its point, on one side of it. */
function beside(request: LabelRequest, side: 1 | -1, panel: Size): PlacedLabel {
  const { at, name, grows } = request;
  const scale = panel.textScale ?? 1;
  const fontSize = FONT_SIZE * scale;
  const lineHeight = LINE_HEIGHT * scale;
  const room = (side === 1 ? panel.width - at.x : at.x) - GAP - PADDING - EDGE;
  const lines = wrapLabel(name, room, fontSize);
  const x = at.x + side * GAP;
  const extra = (lines.length - 1) * lineHeight;
  const firstY = at.y - { up: extra, down: 0, both: extra / 2 }[grows];
  const width = Math.max(...lines.map((line) => textWidth(line, fontSize))) + 2 * PADDING;
  const left = side === 1 ? x - PADDING : x + PADDING - width;
  const top = firstY - lineHeight / 2 - PADDING / 2;
  const box = { left, top, right: left + width, bottom: top + lines.length * lineHeight + PADDING };
  return { ...request, lines, x, firstY, anchor: side === 1 ? "start" : "end", box, fontSize, lineHeight };
}

/** The same label moved, to stay whole inside the panel or to get out of another's way. */
function moved(label: PlacedLabel, dx: number, dy: number): PlacedLabel {
  const { left, top, right, bottom } = label.box;
  const box = { left: left + dx, top: top + dy, right: right + dx, bottom: bottom + dy };
  return { ...label, x: label.x + dx, firstY: label.firstY + dy, box };
}

/** Where a required name may also go: pushed inside the panel, then a step up or down. */
function elsewhere(options: readonly PlacedLabel[], panel: Size): PlacedLabel[] {
  return [0, -1, 1, -2, 2].flatMap((steps) =>
    options.map((label) => {
      const { left, right, top, bottom } = label.box;
      const dx = Math.max(-left, 0) - Math.max(right - panel.width, 0);
      return moved(label, dx, steps * (bottom - top));
    }),
  );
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
    let fit = options.find((label) => inside(label.box, panel) && free(label.box));
    if (!fit && request.required) {
      const others = elsewhere(options, panel);
      fit = others.find((label) => free(label.box)) ?? others[0];
    }
    if (fit) placed.push(fit);
  }
  return placed;
}
