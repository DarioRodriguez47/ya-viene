import type { Prediction, Vehicle } from "../types";

export const T0 = Date.parse("2026-01-10T12:00:00.000Z");
export const at = (seconds: number) => new Date(T0 + seconds * 1000).toISOString();
const TRIP = "00000000-0000-4000-8000-000000000001";

export const vehicle = (changes: Partial<Vehicle> = {}): Vehicle => ({
  vehicleId: "BUS-1",
  tripId: TRIP,
  lineId: "trole-c1",
  direction: "northbound",
  recordedAt: at(0),
  latitude: -0.2,
  longitude: -78.5,
  speedKmh: 20,
  progressMeters: 100,
  offRouteMeters: 0,
  ...changes,
});

/** Arrival times are given as [earliest, latest] seconds after T0. */
export const prediction = (
  stops: Record<string, [number, number]>,
  changes: Partial<Prediction> = {},
): Prediction => ({
  vehicleId: "BUS-1",
  tripId: TRIP,
  lineId: "trole-c1",
  direction: "northbound",
  basedOn: at(0),
  arrivals: Object.entries(stops).map(([stopId, [earliest, latest]]) => ({
    stopId,
    earliestAt: at(earliest),
    expectedAt: at((earliest + latest) / 2),
    latestAt: at(latest),
  })),
  ...changes,
});
