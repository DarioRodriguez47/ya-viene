import {
  EMPTY_LINE,
  type ConnectionStatus,
  type LineData,
  type LineStream,
} from "@yaviene/client";
import { readJson, writeJson, type KeyValueStore } from "./storage";

export interface FeedState {
  readonly data: LineData;
  /** Server time minus phone time. */
  readonly clockOffsetMs: number;
  /** Phone time of the data, null when there has never been any. */
  readonly updatedAt: number | null;
  /** "idle" while nobody is looking at the line. */
  readonly connection: ConnectionStatus | "idle";
}

type Snapshot = Pick<FeedState, "data" | "clockOffsetMs"> & { readonly updatedAt: number };

/** Buses report every few seconds; writing the snapshot that often would only wear the phone. */
const SAVE_EVERY_MS = 5_000;

const INITIAL: FeedState = {
  data: EMPTY_LINE,
  clockOffsetMs: 0,
  updatedAt: null,
  connection: "idle",
};

const isSnapshot = (value: unknown): value is Snapshot =>
  typeof value === "object" &&
  value !== null &&
  "data" in value &&
  "clockOffsetMs" in value &&
  "updatedAt" in value &&
  typeof value.updatedAt === "number";

/** One line as the phone knows it: the stored snapshot, replaced by the live one while watched. */
export class LineFeed {
  private state = INITIAL;
  private stream: LineStream | null = null;
  private unsubscribe: (() => void) | null = null;
  private watchers = 0;
  private savedAt = 0;
  private readonly listeners = new Set<() => void>();

  constructor(
    private readonly key: string,
    private readonly createStream: () => LineStream,
    private readonly store: KeyValueStore,
  ) {
    void this.restore();
  }

  readonly getSnapshot = (): FeedState => this.state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  /** Keeps the live connection open until the returned function is called by every watcher. */
  watch(): () => void {
    this.watchers += 1;
    if (this.watchers === 1) this.open();
    return () => {
      this.watchers -= 1;
      if (this.watchers === 0) this.close();
    };
  }

  private open(): void {
    // A new stream each time: a stopped one would still call its old data live.
    const stream = this.createStream();
    this.stream = stream;
    this.unsubscribe = stream.subscribe(() => this.receive(stream));
    stream.start();
    this.update({ connection: stream.getSnapshot().status });
  }

  private close(): void {
    this.unsubscribe?.();
    this.stream?.stop();
    this.stream = null;
    this.update({ connection: "idle" });
    void this.save();
  }

  private receive(stream: LineStream): void {
    const { status, data, clockOffsetMs, updatedAt } = stream.getSnapshot();
    if (updatedAt === null) {
      this.update({ connection: status });
      return;
    }
    this.update({ connection: status, data, clockOffsetMs, updatedAt });
    if (updatedAt - this.savedAt >= SAVE_EVERY_MS) void this.save();
  }

  private async restore(): Promise<void> {
    const stored = await readJson(this.store, this.key, isSnapshot);
    if (!stored || this.state.updatedAt !== null) return;
    const { data, clockOffsetMs, updatedAt } = stored;
    this.savedAt = updatedAt;
    this.update({ data, clockOffsetMs, updatedAt });
  }

  private async save(): Promise<void> {
    const { data, clockOffsetMs, updatedAt } = this.state;
    if (updatedAt === null || updatedAt === this.savedAt) return;
    this.savedAt = updatedAt;
    await writeJson(this.store, this.key, { data, clockOffsetMs, updatedAt });
  }

  private update(changes: Partial<FeedState>): void {
    this.state = { ...this.state, ...changes };
    this.listeners.forEach((listener) => listener());
  }
}

/** One feed per line, shared by every stop of that line on screen. */
export class LineFeeds {
  private readonly feeds = new Map<string, LineFeed>();

  constructor(
    private readonly createStream: (lineId: string) => LineStream,
    private readonly store: KeyValueStore,
  ) {}

  get(lineId: string): LineFeed {
    const existing = this.feeds.get(lineId);
    if (existing) return existing;
    const feed = new LineFeed(`snapshot:${lineId}`, () => this.createStream(lineId), this.store);
    this.feeds.set(lineId, feed);
    return feed;
  }
}
