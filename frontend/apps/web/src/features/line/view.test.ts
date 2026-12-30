import { describe, expect, it } from "vitest";
import network from "../../../../../../data/network.json";
import { frameOf, mapModel } from "./mapModel";
import { placeLabels } from "./placeLabels";
import {
  backdropShift,
  CLOSEST_METERS,
  coversPanel,
  fitLine,
  FOCUS_METERS,
  focusOn,
  isWholeLine,
  limit,
  pan,
  toDrawing,
  toPanel,
  viewBox,
  wholeWidth,
  zoom,
  type Frame,
  type View,
} from "./view";

const FRAME: Frame = {
  panel: { width: 400, height: 600 },
  line: { left: 400, top: 100, right: 600, bottom: 900 },
  area: { left: -2000, top: -500, right: 3000, bottom: 1500 },
  unitsPerMeter: 0.1,
};

function expectInside(view: View, frame: Frame) {
  const [left, top, width, height] = viewBox(view, frame).split(" ").map(Number) as number[];
  expect(left).toBeGreaterThanOrEqual(frame.area.left - 1e-6);
  expect(top).toBeGreaterThanOrEqual(frame.area.top - 1e-6);
  expect((left ?? 0) + (width ?? 0)).toBeLessThanOrEqual(frame.area.right + 1e-6);
  expect((top ?? 0) + (height ?? 0)).toBeLessThanOrEqual(frame.area.bottom + 1e-6);
}

describe("view of the map", () => {
  it("shows the whole line with both ends inside the panel", () => {
    const view = fitLine(FRAME);
    for (const [x, y] of [
      [400, 100],
      [600, 900],
    ] as const) {
      const pixel = toPanel(view, { x, y }, FRAME);
      expect(pixel.x).toBeGreaterThan(0);
      expect(pixel.x).toBeLessThan(400);
      expect(pixel.y).toBeGreaterThan(0);
      expect(pixel.y).toBeLessThan(600);
    }
    expect(isWholeLine(view, FRAME)).toBe(true);
  });

  it("goes no further out than the whole line and no closer than the closest width", () => {
    const view = fitLine(FRAME);

    expect(zoom(view, 0.01, FRAME).width).toBeCloseTo(wholeWidth(FRAME));
    expect(zoom(view, 1000, FRAME).width).toBeCloseTo(CLOSEST_METERS * FRAME.unitsPerMeter);
  });

  it("never leaves the drawn area", () => {
    const near = zoom(fitLine(FRAME), 8, FRAME);

    expectInside(pan(near, 1e6, 1e6, FRAME), FRAME);
    expectInside(pan(near, -1e6, -1e6, FRAME), FRAME);
    expectInside(limit({ x: 1e6, y: -1e6, width: 1e6 }, FRAME), FRAME);
  });

  it("keeps under the pointer what was there", () => {
    const view = fitLine(FRAME);
    const pixel = { x: 250, y: 200 };
    const near = zoom(view, 2, FRAME, pixel);

    const before = toDrawing(view, pixel, FRAME);
    const after = toDrawing(near, pixel, FRAME);

    expect(after.x).toBeCloseTo(before.x);
    expect(after.y).toBeCloseTo(before.y);
  });

  it("moves the drawing with the hand", () => {
    const near = zoom(fitLine(FRAME), 5, FRAME);
    const before = toPanel(near, { x: 500, y: 500 }, FRAME);

    const after = toPanel(pan(near, 30, -20, FRAME), { x: 500, y: 500 }, FRAME);

    expect(after.x - before.x).toBeCloseTo(30);
    expect(after.y - before.y).toBeCloseTo(-20);
  });

  it("centres the chosen stop, about 1.5 km wide", () => {
    const view = focusOn({ x: 500, y: 500 }, FRAME);

    expect(view).toEqual({ x: 500, y: 500, width: FOCUS_METERS * FRAME.unitsPerMeter });
  });

  it.each([
    { width: 320, height: 512 },
    { width: 390, height: 512 },
    { width: 699, height: 512 },
    { width: 384, height: 600 },
    { width: 400, height: 700 },
  ])("has streets on the whole panel of $width × $height for the three lines", (panel) => {
    for (const line of network.lines) {
      for (const route of line.directions) {
        const model = mapModel(route as never);
        const frame = frameOf(model, panel);
        const view = fitLine(frame);

        expectInside(view, frame);
        expect(toPanel(view, model.north, frame).y).toBeGreaterThanOrEqual(0);
        expect(toPanel(view, model.south, frame).y).toBeLessThanOrEqual(panel.height);
      }
    }
  });
});

describe("names on the map", () => {
  const panel = { width: 400, height: 600 };
  const at = (id: string, y: number, required = false) => ({
    id,
    name: id,
    at: { x: 200, y },
    grows: "both" as const,
    required,
  });

  it("leaves out a name that would cover an earlier one on either side", () => {
    const placed = placeLabels([at("Chosen", 300, true), at("Uno", 301), at("Dos", 302), at("Free", 400)], panel);

    expect(placed.map((label) => label.id)).toEqual(["Chosen", "Uno", "Free"]);
  });

  it("uses the other side before giving up", () => {
    const [first, second] = placeLabels([at("Uno", 300), at("Dos", 301)], panel);

    expect([first?.anchor, second?.anchor]).toEqual(["start", "end"]);
  });

  it("writes a required name even over another one", () => {
    const placed = placeLabels([at("Uno", 300), at("Dos", 300), at("Tres", 300, true)], panel);

    expect(placed.map((label) => label.id)).toContain("Tres");
  });
});

describe("painted picture of the streets", () => {
  it("moves and scales it so that it matches the view", () => {
    const painted = fitLine(FRAME);
    const view = zoom(painted, 2, FRAME, { x: 100, y: 100 });
    const shift = backdropShift(painted, view, FRAME);
    const point = { x: 500, y: 300 };
    const before = toPanel(painted, point, FRAME);
    const after = toPanel(view, point, FRAME);

    expect(200 + shift.x + shift.scale * (before.x - 200)).toBeCloseTo(after.x);
    expect(300 + shift.y + shift.scale * (before.y - 300)).toBeCloseTo(after.y);
  });

  it("is painted again once it no longer covers the panel or is stretched too far", () => {
    expect(coversPanel({ x: 0, y: 0, scale: 1 }, FRAME)).toBe(true);
    expect(coversPanel({ x: 201, y: 0, scale: 1 }, FRAME)).toBe(false);
    expect(coversPanel({ x: 0, y: 0, scale: 0.4 }, FRAME)).toBe(false);
    expect(coversPanel({ x: 0, y: 0, scale: 5 }, FRAME)).toBe(false);
  });
});

describe("names with larger text", () => {
  const panel = { width: 320, height: 500, textScale: 2 };
  const name = (id: string, x: number, y: number) => ({
    id,
    name: "De Las Universidades",
    at: { x, y },
    grows: "both" as const,
    required: true,
  });

  it("grow with the page's text, stay inside the panel and do not cover each other", () => {
    const [first, second] = placeLabels([name("a", 160, 200), name("b", 170, 210)], panel);
    if (!first || !second) throw new Error("a required name is missing");

    expect(first.fontSize).toBe(28);
    for (const { box } of [first, second]) {
      expect(box.left).toBeGreaterThanOrEqual(0);
      expect(box.right).toBeLessThanOrEqual(panel.width);
    }
    const apart = first.box.bottom <= second.box.top || second.box.bottom <= first.box.top;
    expect(apart || first.box.right <= second.box.left || second.box.right <= first.box.left).toBe(true);
  });
});
