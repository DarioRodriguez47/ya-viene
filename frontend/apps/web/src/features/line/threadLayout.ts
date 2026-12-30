import type { Direction, Stop, Vehicle } from "@yaviene/client";

/** North is always on top, whichever way the passenger travels. Stops arrive ordered by progress. */
const NORTH_FIRST: Record<Direction, <T>(byProgress: readonly T[]) => T[]> = {
  northbound: (items) => [...items].reverse(),
  southbound: (items) => [...items],
};

export const northFirst = (direction: Direction, stops: readonly Stop[]): Stop[] =>
  NORTH_FIRST[direction](stops);

/** Rows are evenly spaced, so a bus sits between two stops by its share of that stretch. */
export function rowOfProgress(
  progressMeters: number,
  direction: Direction,
  stops: readonly Stop[],
): number {
  const next = stops.findIndex((stop) => stop.progressMeters > progressMeters);
  const last = stops.length - 1;
  const byProgress = next === -1 ? last : indexBetween(progressMeters, stops, next);
  return direction === "northbound" ? last - byProgress : byProgress;
}

function indexBetween(progressMeters: number, stops: readonly Stop[], next: number): number {
  const from = stops[next - 1];
  const to = stops[next];
  if (!from || !to) return 0;
  const share = (progressMeters - from.progressMeters) / (to.progressMeters - from.progressMeters);
  return next - 1 + share;
}

export interface PlacedBus {
  readonly vehicleId: string;
  readonly row: number;
  /** 0 is next to the thread; buses too close to each other step aside. */
  readonly lane: number;
}

const CROWDED_ROWS = 0.9;
const MAX_LANE = 2;

export function placeBuses(
  vehicles: readonly Vehicle[],
  direction: Direction,
  stops: readonly Stop[],
): PlacedBus[] {
  const placed: PlacedBus[] = [];
  const byRow = vehicles
    .filter((vehicle) => vehicle.direction === direction)
    .map((vehicle) => ({
      vehicleId: vehicle.vehicleId,
      row: rowOfProgress(vehicle.progressMeters, direction, stops),
    }))
    .sort((a, b) => a.row - b.row);

  for (const bus of byRow) {
    const above = placed.at(-1);
    const crowded = above !== undefined && bus.row - above.row < CROWDED_ROWS;
    placed.push({ ...bus, lane: crowded ? Math.min(above.lane + 1, MAX_LANE) : 0 });
  }
  return placed;
}

/** Names of the stops that have a bus right now, for people who cannot see the thread. */
export function stopsWithBus(buses: readonly PlacedBus[], stops: readonly Stop[]): string[] {
  const names = buses.map((bus) => stops[Math.round(bus.row)]?.name);
  return [...new Set(names.filter((name) => name !== undefined))];
}

/** Closer to a stop than this share of a stretch counts as being at it. */
const AT_STOP_ROWS = 0.1;

export interface LocatedBus {
  readonly vehicleId: string;
  readonly place: string;
}

/** Where each bus of this direction is, in words, north to south. */
export function locateBuses(
  vehicles: readonly Vehicle[],
  direction: Direction,
  stops: readonly Stop[],
): LocatedBus[] {
  const names = stops.map((stop) => stop.name);
  return placeBuses(vehicles, direction, stops).map(({ vehicleId, row }) => {
    // Back from rows on screen to the order the bus travels in.
    const travelled = direction === "northbound" ? stops.length - 1 - row : row;
    const nearest = Math.round(travelled);
    const place =
      Math.abs(travelled - nearest) < AT_STOP_ROWS
        ? `En ${names[nearest]}`
        : `Entre ${names[Math.floor(travelled)]} y ${names[Math.ceil(travelled)]}`;
    return { vehicleId, place };
  });
}

/** Whether any bus of this direction has yet to pass the stop. */
export const hasBusBefore = (vehicles: readonly Vehicle[], direction: Direction, stop: Stop): boolean =>
  vehicles.some(
    (vehicle) => vehicle.direction === direction && vehicle.progressMeters < stop.progressMeters,
  );
