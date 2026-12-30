/** A direction of a line in the drawing's units. */
import type { LineDirection } from "@yaviene/client";
import { fitPath, type Point, type Projection } from "./projection";
import bounds from "./streetBounds.json";
import type { Box, Frame, Size } from "./view";

const METERS_PER_DEGREE = 111_320;

export interface MapStop {
  readonly id: string;
  readonly name: string;
  readonly at: Point;
}

export interface MapModel {
  readonly project: Projection["project"];
  readonly path: readonly Point[];
  /** The two ends of the drawn path, where the terminals are written. */
  readonly north: Point;
  readonly south: Point;
  readonly stops: readonly MapStop[];
  readonly line: Box;
  readonly area: Box;
  readonly unitsPerMeter: number;
}

export function mapModel(route: LineDirection): MapModel {
  const { project } = fitPath(route.path);
  const path = route.path.map(([longitude = 0, latitude = 0]) => project(longitude, latitude));
  const north = path.reduce((best, point) => (point.y < best.y ? point : best));
  const south = path.reduce((best, point) => (point.y > best.y ? point : best));
  const xs = path.map((point) => point.x);
  const northWest = project(bounds.west, bounds.north);
  const southEast = project(bounds.east, bounds.south);
  return {
    project,
    path,
    north,
    south,
    stops: route.stops.map(({ id, name, longitude, latitude }) => ({
      id,
      name,
      at: project(longitude, latitude),
    })),
    line: { left: Math.min(...xs), top: north.y, right: Math.max(...xs), bottom: south.y },
    area: { left: northWest.x, top: northWest.y, right: southEast.x, bottom: southEast.y },
    unitsPerMeter: (project(bounds.west + 1, bounds.north).x - northWest.x) / METERS_PER_DEGREE,
  };
}

export const frameOf = ({ line, area, unitsPerMeter }: MapModel, panel: Size): Frame => ({
  panel,
  line,
  area,
  unitsPerMeter,
});
