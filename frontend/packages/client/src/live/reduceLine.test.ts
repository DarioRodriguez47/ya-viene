import { describe, expect, it } from "vitest";
import { at, prediction, vehicle } from "../testing/builders";
import type { LiveMessage } from "../types";
import { EMPTY_LINE, reduceLine } from "./reduceLine";

const snapshot: LiveMessage = {
  type: "snapshot",
  sentAt: at(0),
  vehicles: [vehicle()],
  arrivals: [prediction({ a: [60, 120] })],
};
const loaded = reduceLine(EMPTY_LINE, snapshot);

describe("reduceLine", () => {
  it("replaces everything on a snapshot", () => {
    const next = reduceLine(loaded, { ...snapshot, vehicles: [], arrivals: [] });
    expect(next).toEqual(EMPTY_LINE);
  });

  it("moves a vehicle and adds a new one", () => {
    const moved = reduceLine(loaded, {
      type: "vehicle",
      vehicle: vehicle({ recordedAt: at(5), progressMeters: 200 }),
    });
    const added = reduceLine(moved, { type: "vehicle", vehicle: vehicle({ vehicleId: "BUS-2" }) });
    expect(added.vehicles.map((item) => [item.vehicleId, item.progressMeters])).toEqual([
      ["BUS-1", 200],
      ["BUS-2", 100],
    ]);
  });

  it("ignores facts older than what it already has", () => {
    const older = reduceLine(loaded, { type: "vehicle", vehicle: vehicle({ recordedAt: at(-9) }) });
    const stale = reduceLine(loaded, {
      type: "arrivals",
      arrivals: prediction({ a: [1, 2] }, { basedOn: at(-9) }),
    });
    expect(older).toBe(loaded);
    expect(stale.arrivals).toBe(loaded.arrivals);
  });

  it("forgets the previous trip's prediction when a new trip starts", () => {
    const next = reduceLine(loaded, {
      type: "vehicle",
      vehicle: vehicle({ tripId: "00000000-0000-4000-8000-000000000002", recordedAt: at(5) }),
    });
    expect(next.arrivals).toEqual([]);
  });

  it("removes a vehicle that is gone together with its arrivals", () => {
    expect(reduceLine(loaded, { type: "vehicle-gone", vehicleId: "BUS-1" })).toEqual(EMPTY_LINE);
  });

  it("ignores message types it does not know", () => {
    expect(reduceLine(loaded, { type: "toString" } as unknown as LiveMessage)).toBe(loaded);
  });
});
