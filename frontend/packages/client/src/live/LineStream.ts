import type { LiveMessage } from "../types";
import { reconnectDelayMs } from "./backoff";
import { EMPTY_LINE, reduceLine, type LineData } from "./reduceLine";
import type { OpenSocket, Socket } from "./socket";

export type ConnectionStatus = "connecting" | "live" | "reconnecting" | "unknown-line";

export interface LineStreamState {
  readonly status: ConnectionStatus;
  readonly data: LineData;
  /** Server time minus device time, measured on each snapshot. */
  readonly clockOffsetMs: number;
  /** Device time of the last message, null before the first one. */
  readonly updatedAt: number | null;
}

export interface Timers {
  set(callback: () => void, delayMs: number): unknown;
  clear(handle: unknown): void;
}

export interface LineStreamDependencies {
  readonly url: string;
  readonly openSocket: OpenSocket;
  readonly now: () => number;
  readonly timers: Timers;
  readonly random: () => number;
}

const UNKNOWN_LINE_CODE = 4404;
/** Buses report every few seconds, so this much silence means a dead connection. */
export const SILENCE_LIMIT_MS = 20_000;

const INITIAL_STATE: LineStreamState = {
  status: "connecting",
  data: EMPTY_LINE,
  clockOffsetMs: 0,
  updatedAt: null,
};

function parseMessage(text: string): LiveMessage | null {
  try {
    const value: unknown = JSON.parse(text);
    return typeof value === "object" && value !== null ? (value as LiveMessage) : null;
  } catch {
    return null;
  }
}

/** Live state of one line: subscribe, start, and it keeps itself connected until stopped. */
export class LineStream {
  private state = INITIAL_STATE;
  private socket: Socket | null = null;
  private retryTimer: unknown = null;
  private silenceTimer: unknown = null;
  private attempt = 0;
  private readonly listeners = new Set<() => void>();

  constructor(private readonly deps: LineStreamDependencies) {}

  readonly getSnapshot = (): LineStreamState => this.state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  start(): void {
    if (this.socket || this.state.status === "unknown-line") return;
    this.connect();
  }

  stop(): void {
    this.disconnect();
  }

  /** Drops the current connection and opens another, for example when the network comes back. */
  restart(): void {
    if (this.state.status === "unknown-line") return;
    this.disconnect();
    this.attempt = 0;
    this.update({ status: "reconnecting" });
    this.connect();
  }

  /** The connection is known to be dead: stop presenting the data as live and keep retrying. */
  interrupt(): void {
    if (this.state.status === "unknown-line") return;
    this.disconnect();
    this.scheduleRetry();
  }

  private connect(): void {
    this.socket = this.deps.openSocket(this.deps.url, {
      onMessage: (text) => this.receive(text),
      onClose: (code) => this.closed(code),
    });
    this.watchSilence();
  }

  private disconnect(): void {
    this.deps.timers.clear(this.retryTimer);
    this.deps.timers.clear(this.silenceTimer);
    this.socket?.close();
    this.socket = null;
  }

  private receive(text: string): void {
    const message = parseMessage(text);
    if (!message) return;
    const receivedAt = this.deps.now();
    this.watchSilence();
    const data = reduceLine(this.state.data, message);
    if (message.type !== "snapshot") {
      this.update({ data, updatedAt: receivedAt });
      return;
    }
    this.attempt = 0;
    this.update({
      data,
      updatedAt: receivedAt,
      status: "live",
      clockOffsetMs: Date.parse(message.sentAt) - receivedAt,
    });
  }

  private closed(code: number): void {
    this.disconnect();
    if (code === UNKNOWN_LINE_CODE) {
      this.update({ status: "unknown-line" });
      return;
    }
    this.scheduleRetry();
  }

  private scheduleRetry(): void {
    const delay = reconnectDelayMs(this.attempt, this.deps.random());
    this.attempt += 1;
    this.update({ status: "reconnecting" });
    this.retryTimer = this.deps.timers.set(() => this.connect(), delay);
  }

  private watchSilence(): void {
    this.deps.timers.clear(this.silenceTimer);
    this.silenceTimer = this.deps.timers.set(() => this.interrupt(), SILENCE_LIMIT_MS);
  }

  private update(changes: Partial<LineStreamState>): void {
    this.state = { ...this.state, ...changes };
    this.listeners.forEach((listener) => listener());
  }
}
