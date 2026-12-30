export interface Point {
  readonly x: number;
  readonly y: number;
}

export interface Projection {
  readonly width: number;
  readonly height: number;
  project(longitude: number, latitude: number): Point;
}

const SIZE = 1000;
/** Quito's lines are very narrow; a minimum width leaves room for the labels. */
const MIN_ASPECT = 0.8;
const MARGIN = 60;

/** Flat projection, north up. Enough at the equator and across one city. */
export function fitPath(path: readonly (readonly number[])[]): Projection {
  const longitudes = path.map(([longitude = 0]) => longitude);
  const latitudes = path.map(([, latitude = 0]) => latitude);
  const west = Math.min(...longitudes);
  const north = Math.max(...latitudes);
  const spanX = Math.max(...longitudes) - west;
  const spanY = north - Math.min(...latitudes);
  const scale = (SIZE - 2 * MARGIN) / Math.max(spanX, spanY, Number.EPSILON);
  const height = spanY * scale + 2 * MARGIN;
  const width = Math.max(spanX * scale + 2 * MARGIN, height * MIN_ASPECT);
  const offsetX = (width - spanX * scale) / 2;

  return {
    width,
    height,
    project: (longitude, latitude) => ({
      x: offsetX + (longitude - west) * scale,
      y: MARGIN + (north - latitude) * scale,
    }),
  };
}
