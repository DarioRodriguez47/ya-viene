import type { Line, LineSummary, LiveMessage, Pipeline, Vehicle } from "@yaviene/client";

export const SUMMARY: LineSummary = {
  id: "trole-c1",
  code: "C1",
  name: "Trolebús C1",
  system: "trolebus",
  southTerminal: "El Recreo",
  northTerminal: "El Labrador",
};

const stop = (direction: string, slug: string, name: string, progressMeters: number) => ({
  id: `trole-c1:${direction}:${slug}`,
  name,
  latitude: -0.25 + progressMeters / 100_000,
  longitude: -78.5,
  progressMeters,
});

export const LINE: Line = {
  ...SUMMARY,
  directions: [
    {
      direction: "northbound",
      lengthMeters: 2000,
      path: [
        [-78.5, -0.25],
        [-78.5, -0.23],
      ],
      stops: [
        stop("northbound", "el-recreo", "El Recreo", 0),
        stop("northbound", "villaflora", "Villaflora", 1000),
        stop("northbound", "el-labrador", "El Labrador", 2000),
      ],
    },
    {
      direction: "southbound",
      lengthMeters: 2000,
      path: [
        [-78.5, -0.23],
        [-78.5, -0.25],
      ],
      stops: [
        stop("southbound", "el-labrador", "El Labrador", 0),
        stop("southbound", "villaflora", "Villaflora", 1000),
        stop("southbound", "el-recreo", "El Recreo", 2000),
      ],
    },
  ],
};

export const VILLAFLORA = "trole-c1:northbound:villaflora";
const TRIP = "00000000-0000-4000-8000-000000000001";

export const bus = (vehicleId: string, progressMeters: number): Vehicle => ({
  vehicleId,
  tripId: TRIP,
  lineId: "trole-c1",
  direction: "northbound",
  recordedAt: new Date().toISOString(),
  latitude: -0.245,
  longitude: -78.5,
  speedKmh: 20,
  progressMeters,
  offRouteMeters: 0,
});

/** A snapshot with one bus per [earliest, latest] pair, in seconds from now, heading to a stop. */
export function snapshot(ranges: [number, number][] = [], stopId = VILLAFLORA): LiveMessage {
  const at = (seconds: number) => new Date(Date.now() + seconds * 1000).toISOString();
  return {
    type: "snapshot",
    sentAt: at(0),
    vehicles: ranges.map((_, index) => bus(`C1-${index + 1}`, 400)),
    arrivals: ranges.map(([earliest, latest], index) => ({
      vehicleId: `C1-${index + 1}`,
      tripId: TRIP,
      lineId: "trole-c1",
      direction: "northbound",
      basedOn: at(0),
      arrivals: [
        { stopId, earliestAt: at(earliest), expectedAt: at((earliest + latest) / 2), latestAt: at(latest) },
      ],
    })),
  };
}

export const PIPELINE: Pipeline = {
  status: "flowing",
  activeVehicles: 12,
  lastMovementAt: new Date().toISOString(),
  consumers: [{ group: "tracking", lag: 3, pending: 0 }],
  partitions: Array.from({ length: 8 }, (_, partition) => ({
    partition,
    owner: partition % 2 ? "tracking-2" : "tracking-1",
  })),
};
