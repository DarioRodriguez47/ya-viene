import type { AccuracyReport, Pipeline } from "@yaviene/client";

const PARTITIONS = 8;
const FAULT_COOLDOWN_MS = 30_000;
/** Until the lease expires the dead worker still shows as the owner. */
const DEAD_LEASE_MS = 1_500;
const TAKEOVER_MS = 5_000;
const WORKERS = ["tracking-1", "tracking-2"] as const;

/** A two-worker pipeline: crashing one leaves its partitions without owner until the other takes over. */
export class FakePipeline {
  private readonly cooldownMs: number;

  constructor(cooldownMs = FAULT_COOLDOWN_MS) {
    this.cooldownMs = cooldownMs;
  }

  private faultAt = Number.NEGATIVE_INFINITY;
  private crashed = 1;

  /** Returns the seconds to wait when the fault is refused, or null when it is accepted. */
  crash(now: number): number | null {
    const remaining = this.faultAt + this.cooldownMs - now;
    if (remaining > 0) return Math.ceil(remaining / 1000);
    this.faultAt = now;
    this.crashed = this.crashed === 0 ? 1 : 0;
    return null;
  }

  read(now: number, activeVehicles: number): Pipeline {
    const sinceFault = now - this.faultAt;
    const down = sinceFault >= DEAD_LEASE_MS && sinceFault < TAKEOVER_MS;
    return {
      status: down ? "delayed" : "flowing",
      activeVehicles,
      lastMovementAt: new Date(now - 800).toISOString(),
      consumers: [
        { group: "tracking", lag: down ? 260 : 3, pending: down ? 41 : 1 },
        { group: "arrivals", lag: 2, pending: 0 },
      ],
      partitions: Array.from({ length: PARTITIONS }, (_, partition) => ({
        partition,
        owner: this.ownerOf(partition, sinceFault),
      })),
    };
  }

  private ownerOf(partition: number, sinceFault: number): string | null {
    const usual = partition % WORKERS.length;
    const affected = usual === this.crashed && sinceFault < FAULT_COOLDOWN_MS;
    if (!affected || sinceFault < DEAD_LEASE_MS) return WORKERS[usual] ?? null;
    if (sinceFault < TAKEOVER_MS) return null;
    return WORKERS[1 - usual] ?? null;
  }
}

export const ACCURACY: AccuracyReport = {
  windowMinutes: 60,
  observedArrivals: 412,
  buckets: [
    { horizonMinutes: "0-3", samples: 188, meanAbsoluteErrorSeconds: 24, baselineErrorSeconds: 51, intervalCoverage: 0.86 },
    { horizonMinutes: "3-10", samples: 157, meanAbsoluteErrorSeconds: 58, baselineErrorSeconds: 133, intervalCoverage: 0.81 },
    { horizonMinutes: "10-30", samples: 67, meanAbsoluteErrorSeconds: 142, baselineErrorSeconds: 318, intervalCoverage: 0.74 },
  ],
};
