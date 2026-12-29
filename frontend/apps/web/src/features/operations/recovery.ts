import type { Pipeline } from "@yaviene/client";

type Partitions = Pipeline["partitions"];

/** Every partition must keep an owner this long before the recovery is believed. */
export const SETTLE_MS = 2_000;
/** With no visible change after this long, there is nothing honest to report. */
export const UNSEEN_MS = 20_000;
/** Above this gap between two answers, the measured time is only an upper bound. */
const BLIND_MS = 2_000;

export interface Measuring {
  readonly phase: "measuring";
  readonly startedAt: number;
  readonly owners: ReadonlyMap<number, string | null>;
  readonly affected: readonly number[];
  readonly sawOrphan: boolean;
  readonly seenAt: number;
  /** First poll since the last change in which every partition had an owner. */
  readonly ownedSince: number | null;
  readonly blind: boolean;
}

export interface Recovered {
  readonly phase: "recovered";
  readonly affected: readonly number[];
  readonly seconds: number;
  readonly sawOrphan: boolean;
  readonly upperBound: boolean;
}

export type Recovery = Measuring | Recovered | { readonly phase: "unseen" };

const ownersOf = (partitions: Partitions) =>
  new Map(partitions.map(({ partition, owner }) => [partition, owner]));

export const startMeasuring = (partitions: Partitions, at: number): Measuring => ({
  phase: "measuring",
  startedAt: at,
  owners: ownersOf(partitions),
  affected: [],
  sawOrphan: false,
  seenAt: at,
  ownedSince: null,
  blind: false,
});

/**
 * Folds one poll into the measurement. A partition is affected when it has no owner or its owner
 * changed, so a takeover that happened between two polls still counts.
 */
export function observe(recovery: Recovery | null, partitions: Partitions, at: number): Recovery | null {
  if (recovery?.phase !== "measuring" || at <= recovery.seenAt) return recovery;

  const changed = partitions.filter(
    ({ partition, owner }) => owner === null || owner !== recovery.owners.get(partition),
  );
  const affected = [...new Set([...recovery.affected, ...changed.map(({ partition }) => partition)])];
  const next: Measuring = {
    ...recovery,
    owners: ownersOf(partitions),
    affected: affected.sort((a, b) => a - b),
    seenAt: at,
  };

  if (affected.length === 0) {
    return at - recovery.startedAt >= UNSEEN_MS ? { phase: "unseen" } : next;
  }
  if (partitions.some(({ owner }) => owner === null)) {
    return { ...next, sawOrphan: true, ownedSince: null, blind: false };
  }
  if (changed.length > 0 || recovery.ownedSince === null) {
    return { ...next, ownedSince: at, blind: at - recovery.seenAt > BLIND_MS };
  }
  if (at - recovery.ownedSince < SETTLE_MS) return next;
  return {
    phase: "recovered",
    affected: next.affected,
    seconds: (recovery.ownedSince - recovery.startedAt) / 1000,
    sawOrphan: recovery.sawOrphan,
    upperBound: recovery.blind,
  };
}
