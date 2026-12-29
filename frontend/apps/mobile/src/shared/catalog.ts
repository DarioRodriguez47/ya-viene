import type { Line, LineSummary, NetworkApi } from "@yaviene/client";
import { readJson, writeJson, type KeyValueStore } from "./storage";

export interface Cached<T> {
  cached(): Promise<T | null>;
  /** Asks the server and remembers the answer. */
  refresh(): Promise<T>;
}

const isLines = (value: unknown): value is LineSummary[] => Array.isArray(value);
const isLine = (value: unknown): value is Line =>
  typeof value === "object" && value !== null && "directions" in value;

/** The last network received stays on the phone, so it can be read with no signal. */
export class Catalog {
  constructor(
    private readonly network: Pick<NetworkApi, "listLines" | "getLine">,
    private readonly store: KeyValueStore,
  ) {}

  lines(): Cached<LineSummary[]> {
    return this.entry("network:lines", isLines, () => this.network.listLines());
  }

  line(lineId: string): Cached<Line> {
    return this.entry(`network:line:${lineId}`, isLine, () => this.network.getLine(lineId));
  }

  private entry<T>(
    key: string,
    isValid: (value: unknown) => value is T,
    fetch: () => Promise<T>,
  ): Cached<T> {
    return {
      cached: () => readJson(this.store, key, isValid),
      refresh: async () => {
        const value = await fetch();
        await writeJson(this.store, key, value);
        return value;
      },
    };
  }
}
