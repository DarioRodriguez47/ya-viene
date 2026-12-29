import { describe, expect, it } from "vitest";
import { observe, startMeasuring, type Recovery } from "./recovery";

const owners = (...list: (string | null)[]) => list.map((owner, partition) => ({ partition, owner }));
const HEALTHY = owners("a", "b", "a", "b");
const ORPHANED = owners("a", null, "a", null);
const TAKEN = owners("a", "a", "a", "a");

const replay = (polls: [number, ReturnType<typeof owners>][]) =>
  polls.reduce<Recovery | null>(
    (recovery, [at, partitions]) => observe(recovery, partitions, at),
    startMeasuring(HEALTHY, 0),
  );

describe("recovery measurement", () => {
  it("waits while the crash is not visible yet", () => {
    expect(replay([[500, HEALTHY], [1000, HEALTHY]])).toMatchObject({ phase: "measuring", affected: [] });
  });

  it("times from the request until every partition has an owner and keeps it", () => {
    const result = replay([
      [500, HEALTHY],
      [1500, ORPHANED],
      [3000, ORPHANED],
      [4500, TAKEN],
      [5500, TAKEN],
      [6500, TAKEN],
    ]);
    expect(result).toEqual({
      phase: "recovered",
      affected: [1, 3],
      seconds: 4.5,
      sawOrphan: true,
      upperBound: false,
    });
  });

  it("notices a takeover that happened between two polls", () => {
    const result = replay([[500, TAKEN], [1500, TAKEN], [2500, TAKEN]]);
    expect(result).toMatchObject({ phase: "recovered", seconds: 0.5, sawOrphan: false });
  });

  it("starts over when more partitions lose their owner", () => {
    const result = replay([
      [500, owners("a", null, "a", "b")],
      [1000, owners("a", "a", "a", "b")],
      [2000, ORPHANED],
      [3000, TAKEN],
      [5000, TAKEN],
    ]);
    expect(result).toMatchObject({ phase: "recovered", seconds: 3 });
  });

  it("reports only an upper bound after a gap without answers", () => {
    const result = replay([[500, ORPHANED], [9000, TAKEN], [10_000, TAKEN], [11_000, TAKEN]]);
    expect(result).toMatchObject({ phase: "recovered", seconds: 9, upperBound: true });
  });

  it("gives no time when nothing ever changed", () => {
    expect(replay([[10_000, HEALTHY], [20_000, HEALTHY]])).toEqual({ phase: "unseen" });
  });
});
