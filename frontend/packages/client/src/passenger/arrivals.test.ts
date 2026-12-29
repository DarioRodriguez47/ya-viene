import { describe, expect, it } from "vitest";
import { prediction, T0 } from "../testing/builders";
import { arrivalsForStop, formatRange, speakRange, toMinuteRange, visibleArrivals } from "./arrivals";

const range = (earliest: number, latest: number) =>
  toMinuteRange(T0 + earliest * 1000, T0 + latest * 1000, T0);

describe("wording", () => {
  it.each([
    [240, 360, "4 a 6 min", "entre 4 y 6 minutos"],
    [250, 350, "4 a 6 min", "entre 4 y 6 minutos"],
    [300, 300, "5 a 6 min", "entre 5 y 6 minutos"],
    [61, 100, "1 a 2 min", "entre 1 y 2 minutos"],
    [30, 200, "menos de 4 min", "en menos de 4 minutos"],
    [-30, 120, "menos de 2 min", "en menos de 2 minutos"],
    [10, 50, "menos de 1 min", "en menos de 1 minuto"],
    [0, 59, "Llegando", "llegando"],
    [-60, 20, "Llegando", "llegando"],
  ])("earliest %is, latest %is reads %s", (earliest, latest, written, spoken) => {
    expect(formatRange(range(earliest, latest))).toBe(written);
    expect(speakRange(range(earliest, latest))).toBe(spoken);
  });
});

describe("arrivals", () => {
  const snapshot = {
    vehicles: [],
    arrivals: [
      prediction({ a: [600, 720], b: [900, 1000] }, { vehicleId: "BUS-LATE" }),
      prediction({ a: [240, 360] }, { vehicleId: "BUS-SOON" }),
      prediction({ a: [-300, -10] }, { vehicleId: "BUS-PAST" }),
    ],
  };

  it("drops arrivals whose latest time has passed", () => {
    expect(visibleArrivals(snapshot, T0).map((item) => item.vehicleId)).not.toContain("BUS-PAST");
    expect(visibleArrivals(snapshot, T0 + 3_600_000)).toEqual([]);
  });

  it("lists one stop's arrivals nearest first", () => {
    const listed = arrivalsForStop(snapshot, "a", T0).map((item) => [item.vehicleId, formatRange(item)]);
    expect(listed).toEqual([
      ["BUS-SOON", "4 a 6 min"],
      ["BUS-LATE", "10 a 12 min"],
    ]);
  });
});
