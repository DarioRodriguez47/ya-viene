import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { bus, LINE, VILLAFLORA } from "../../testing/fixtures";
import { fitPath } from "./projection";
import { RouteMap } from "./RouteMap";
import bounds from "./streetBounds.json";

type Route = (typeof LINE.directions)[number];
const [route, southbound] = LINE.directions as [Route, Route];

const map = (selectedId: string | null = null, direction: Route = route) => (
  <RouteMap line={LINE} route={direction} vehicles={[bus("C1-1", 400)]} selectedId={selectedId} />
);
const drawing = () => screen.getByRole("img", { name: /Trazado real/ });
const viewBox = () => drawing().getAttribute("viewBox") as string;
const viewWidth = () => Number(viewBox().split(" ")[2]);
const panel = () => screen.getByTestId("map-panel");
const press = (name: string) => fireEvent.click(screen.getByRole("button", { name }));
const names = () => screen.queryAllByTestId("map-label").map((label) => label.textContent);

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("streets under the route", () => {
  it("places the image with the projection of the route, so both line up", () => {
    render(map());
    const image = screen.getByTestId("streets");
    const { project } = fitPath(route.path);
    const from = project(bounds.west, bounds.north);
    const to = project(bounds.east, bounds.south);
    const box = ["x", "y", "width", "height"].map((name) => Number(image.getAttribute(name)));

    expect(box).toEqual([from.x, from.y, to.x - from.x, to.y - from.y]);
    expect(image.getAttribute("href")).toBe("/map/streets.svg");
    expect(image.getAttribute("preserveAspectRatio")).toBe("none");
    expect(image.parentElement?.firstElementChild).toBe(image);
  });

  it("leaves the plain panel with the route when the image does not load", () => {
    const { container } = render(map());

    fireEvent.error(screen.getByTestId("streets"));

    expect(screen.queryByTestId("streets")).toBeNull();
    expect(container.querySelector("polyline")).toBeTruthy();
    expect(container.querySelectorAll("circle").length).toBeGreaterThan(route.stops.length);
  });
});

describe("zoom of the map", () => {
  it("opens on the whole line, even with a stop already chosen", () => {
    render(map(VILLAFLORA));
    const opened = viewBox();

    press("Ver toda la línea");

    expect(viewBox()).toBe(opened);
    expect(screen.queryByTestId("streets-detail")).toBeNull();
  });

  it("comes close to a chosen stop, names the stops in view and asks for the minor streets", () => {
    const { rerender } = render(map());
    const whole = viewWidth();
    expect(names()).toEqual(["El Labrador", "El Recreo"]);

    rerender(map(VILLAFLORA));

    expect(viewWidth()).toBeLessThan(whole);
    expect(names()[0]).toBe("Villaflora");
    expect(screen.getByTestId("streets-detail").getAttribute("href")).toBe("/map/streets-detail.svg");
  });

  it("leaves a view moved by hand alone until another stop is chosen", () => {
    const { rerender } = render(map());
    rerender(map(VILLAFLORA));
    press("Acercar el mapa");
    fireEvent.keyDown(panel(), { key: "ArrowUp" });
    const moved = viewBox();

    rerender(map(VILLAFLORA));
    expect(viewBox()).toBe(moved);

    rerender(map("trole-c1:northbound:el-labrador"));
    expect(viewBox()).not.toBe(moved);
  });

  it("goes back to the whole line with another direction", () => {
    const { rerender } = render(map());
    rerender(map(VILLAFLORA));

    rerender(map("trole-c1:southbound:villaflora", southbound));

    expect(panel().className).toContain("whole");
  });

  it("zooms, moves and resets with the keyboard, leaving the browser's own zoom alone", () => {
    render(map());
    const opened = viewBox();

    fireEvent.keyDown(panel(), { key: "+", ctrlKey: true });
    expect(viewBox()).toBe(opened);

    fireEvent.keyDown(panel(), { key: "+" });
    const near = viewBox();
    expect(viewWidth()).toBeLessThan(Number(opened.split(" ")[2]));
    fireEvent.keyDown(panel(), { key: "ArrowDown" });
    expect(viewBox()).not.toBe(near);
    fireEvent.keyDown(panel(), { key: "-" });
    fireEvent.keyDown(panel(), { key: "0" });
    expect(viewBox()).toBe(opened);
    expect(panel().getAttribute("tabindex")).toBe("0");
  });

  it("zooms with the wheel, and leaves it to the page once there is nothing to zoom out", () => {
    render(map());
    const opened = viewBox();
    const openedWidth = viewWidth();
    const wheel = (init: WheelEventInit) => {
      let left = true;
      act(() => {
        left = fireEvent.wheel(panel(), init);
      });
      return left;
    };

    expect(wheel({ deltaY: 100 })).toBe(true);
    expect(viewBox()).toBe(opened);

    expect(wheel({ deltaY: -100 })).toBe(false);
    expect(viewWidth()).toBeLessThan(openedWidth);

    // Close up, the wheel downwards is the map's again.
    expect(wheel({ deltaY: 100 })).toBe(false);
    expect(viewWidth()).toBeCloseTo(openedWidth);

    expect(wheel({ deltaY: -100, ctrlKey: true })).toBe(false);
    expect(viewWidth()).toBeLessThan(openedWidth);
  });

  it("moves at once when the device asks for less motion, and glides when it does not", () => {
    const frames: FrameRequestCallback[] = [];
    vi.stubGlobal("requestAnimationFrame", (step: FrameRequestCallback) => frames.push(step));
    vi.stubGlobal("cancelAnimationFrame", () => {});
    const media = vi.fn(() => ({ matches: true }));
    vi.stubGlobal("matchMedia", media);
    render(map());
    const whole = viewWidth();

    press("Acercar el mapa");
    expect(viewWidth()).toBeLessThan(whole);
    press("Ver toda la línea");

    media.mockReturnValue({ matches: false });
    press("Acercar el mapa");
    expect(viewWidth()).toBeCloseTo(whole);
    act(() => frames.at(-1)?.(performance.now() + 1000));
    expect(viewWidth()).toBeLessThan(whole);
  });

  it("keeps a bus at its place on the route at any zoom", () => {
    render(map());
    const before = screen.getByTestId("map-bus").style.transform;

    press("Acercar el mapa");

    expect(screen.getByTestId("map-bus").style.transform).toBe(before);
  });
});
