import type { Line, LineDirection, LiveMessage, Prediction, Vehicle } from "@yaviene/client";

const BUS_SPEED_MPS = 6;
const BUS_SPACING_METERS = 3_800;
const HORIZON_MS = 45 * 60_000;

interface Bus {
  readonly vehicleId: string;
  readonly tripId: string;
  readonly lineId: string;
  readonly direction: LineDirection;
  readonly startMeters: number;
}

export const tripId = (sequence: number) =>
  `00000000-0000-4000-8000-${String(sequence).padStart(12, "0")}`;

export function fleetOf(line: Line): Bus[] {
  return line.directions.flatMap((direction) => {
    const count = Math.ceil(direction.lengthMeters / BUS_SPACING_METERS);
    return Array.from({ length: count }, (_, index) => {
      const sequence = index + 1;
      const side = direction.direction === "northbound" ? "N" : "S";
      return {
        vehicleId: `${line.code}-${side}${sequence}`,
        tripId: tripId(sequence),
        lineId: line.id,
        direction,
        startMeters: index * BUS_SPACING_METERS + 450,
      };
    });
  });
}

const METERS_PER_DEGREE = 111_320;

function pointAt(path: LineDirection["path"], meters: number): [number, number] {
  let travelled = 0;
  for (let index = 1; index < path.length; index += 1) {
    const [fromLon = 0, fromLat = 0] = path[index - 1] ?? [];
    const [toLon = 0, toLat = 0] = path[index] ?? [];
    const length = Math.hypot(toLon - fromLon, toLat - fromLat) * METERS_PER_DEGREE;
    if (travelled + length >= meters) {
      const share = length ? (meters - travelled) / length : 0;
      return [fromLon + (toLon - fromLon) * share, fromLat + (toLat - fromLat) * share];
    }
    travelled += length;
  }
  const [lon = 0, lat = 0] = path.at(-1) ?? [];
  return [lon, lat];
}

const progressAt = (bus: Bus, now: number) =>
  (bus.startMeters + (now / 1000) * BUS_SPEED_MPS) % bus.direction.lengthMeters;

export function vehicleAt(bus: Bus, now: number): Vehicle {
  const progressMeters = progressAt(bus, now);
  const [longitude, latitude] = pointAt(bus.direction.path, progressMeters);
  return {
    vehicleId: bus.vehicleId,
    tripId: bus.tripId,
    lineId: bus.lineId,
    direction: bus.direction.direction,
    recordedAt: new Date(now).toISOString(),
    latitude,
    longitude,
    speedKmh: BUS_SPEED_MPS * 3.6,
    progressMeters,
    offRouteMeters: 0,
  };
}

export function predictionAt(bus: Bus, now: number): Prediction {
  const progress = progressAt(bus, now);
  const iso = (ms: number) => new Date(now + ms).toISOString();
  const arrivals = bus.direction.stops
    .filter((stop) => stop.progressMeters >= progress)
    .map((stop) => ({ stop, expected: ((stop.progressMeters - progress) / BUS_SPEED_MPS) * 1000 }))
    .filter(({ expected }) => expected <= HORIZON_MS)
    .map(({ stop, expected }) => ({
      stopId: stop.id,
      earliestAt: iso(expected * 0.82),
      expectedAt: iso(expected),
      latestAt: iso(expected * 1.22 + 20_000),
    }));

  return {
    vehicleId: bus.vehicleId,
    tripId: bus.tripId,
    lineId: bus.lineId,
    direction: bus.direction.direction,
    basedOn: iso(0),
    arrivals,
  };
}

export function snapshotOf(line: Line, now: number): LiveMessage {
  const fleet = fleetOf(line);
  return {
    type: "snapshot",
    sentAt: new Date(now).toISOString(),
    vehicles: fleet.map((bus) => vehicleAt(bus, now)),
    arrivals: fleet.map((bus) => predictionAt(bus, now)),
  };
}

export function updatesOf(line: Line, now: number): LiveMessage[] {
  return fleetOf(line).flatMap((bus): LiveMessage[] => [
    { type: "vehicle", vehicle: vehicleAt(bus, now) },
    { type: "arrivals", arrivals: predictionAt(bus, now) },
  ]);
}
