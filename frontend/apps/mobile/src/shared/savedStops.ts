import type { Direction, Line, LineSummary } from "@yaviene/client";
import { destinationOf } from "./labels";
import { readJson, writeJson, type KeyValueStore } from "./storage";

/** Enough to show a stop by itself, before or without the network. */
export interface SavedStop {
  readonly stopId: string;
  readonly name: string;
  readonly lineId: string;
  readonly lineCode: string;
  readonly system: LineSummary["system"];
  readonly direction: Direction;
  readonly destination: string;
}

export function stopOf(line: Line, stopId: string): SavedStop | null {
  for (const { direction, stops } of line.directions) {
    const stop = stops.find((candidate) => candidate.id === stopId);
    if (!stop) continue;
    return {
      stopId,
      name: stop.name,
      lineId: line.id,
      lineCode: line.code,
      system: line.system,
      direction,
      destination: destinationOf(line, direction),
    };
  }
  return null;
}

const KEY = "saved-stops";
const isSavedStops = (value: unknown): value is SavedStop[] => Array.isArray(value);

export class SavedStops {
  /** Null until the phone has been read. */
  private stops: readonly SavedStop[] | null = null;
  private readonly listeners = new Set<() => void>();
  private readonly loaded: Promise<void>;

  constructor(private readonly store: KeyValueStore) {
    this.loaded = readJson(store, KEY, isSavedStops).then((stops) => this.publish(stops ?? []));
  }

  readonly getSnapshot = (): readonly SavedStop[] | null => this.stops;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** Saves the stop, or removes it if it was already saved. */
  async toggle(stop: SavedStop): Promise<void> {
    await this.loaded;
    const current = this.stops ?? [];
    const others = current.filter((saved) => saved.stopId !== stop.stopId);
    const next = others.length === current.length ? [...current, stop] : others;
    this.publish(next);
    await writeJson(this.store, KEY, next);
  }

  private publish(stops: readonly SavedStop[]): void {
    this.stops = stops;
    this.listeners.forEach((listener) => listener());
  }
}
