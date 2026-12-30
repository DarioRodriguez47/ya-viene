import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { LINE } from "../../testing/fixtures";
import { fitPath } from "./projection";
import { RouteMap } from "./RouteMap";
import bounds from "./streetBounds.json";

const route = LINE.directions[0] as (typeof LINE.directions)[number];
const renderMap = () => render(<RouteMap line={LINE} route={route} vehicles={[]} selectedId={null} />);

describe("streets under the route", () => {
  afterEach(cleanup);

  it("places the image with the projection of the route, so both line up", () => {
    renderMap();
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
    const { container } = renderMap();

    fireEvent.error(screen.getByTestId("streets"));

    expect(screen.queryByTestId("streets")).toBeNull();
    expect(container.querySelector("polyline")).toBeTruthy();
    expect(container.querySelectorAll("circle").length).toBeGreaterThan(route.stops.length);
  });
});
