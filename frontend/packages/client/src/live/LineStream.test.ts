import { describe, expect, it } from "vitest";
import { at, T0, vehicle } from "../testing/builders";
import { reconnectDelayMs } from "./backoff";
import { LineStream, SILENCE_LIMIT_MS } from "./LineStream";
import type { SocketHandlers } from "./socket";

function harness() {
  let now = T0;
  let nextId = 0;
  const pending = new Map<number, { due: number; callback: () => void }>();
  const sockets: { handlers: SocketHandlers; closed: boolean }[] = [];

  const stream = new LineStream({
    url: "ws://test",
    now: () => now,
    random: () => 0,
    timers: {
      set: (callback, delay) => {
        pending.set(++nextId, { due: now + delay, callback });
        return nextId;
      },
      clear: (handle) => pending.delete(handle as number),
    },
    openSocket: (_url, handlers) => {
      const socket = { handlers, closed: false };
      sockets.push(socket);
      return { close: () => (socket.closed = true) };
    },
  });

  const advance = (ms: number) => {
    const target = now + ms;
    for (;;) {
      const due = [...pending].filter(([, timer]) => timer.due <= target);
      const next = due.sort((a, b) => a[1].due - b[1].due)[0];
      if (!next) break;
      pending.delete(next[0]);
      now = next[1].due;
      next[1].callback();
    }
    now = target;
  };
  const last = () => {
    const socket = sockets.at(-1);
    if (!socket) throw new Error("no socket");
    return socket;
  };
  const send = (message: unknown) => last().handlers.onMessage(JSON.stringify(message));
  const sendSnapshot = (sentAt = at(0)) =>
    send({ type: "snapshot", sentAt, vehicles: [vehicle()], arrivals: [] });

  return { stream, sockets, advance, last, send, sendSnapshot, pending };
}

describe("LineStream", () => {
  it("goes live with the first snapshot and measures the clock difference", () => {
    const { stream, sendSnapshot } = harness();
    stream.start();
    expect(stream.getSnapshot().status).toBe("connecting");
    sendSnapshot(at(90));
    expect(stream.getSnapshot()).toMatchObject({ status: "live", clockOffsetMs: 90_000, updatedAt: T0 });
  });

  it("notifies subscribers and applies updates", () => {
    const { stream, send, sendSnapshot } = harness();
    let calls = 0;
    const unsubscribe = stream.subscribe(() => (calls += 1));
    stream.start();
    sendSnapshot();
    send({ type: "vehicle-gone", vehicleId: "BUS-1" });
    unsubscribe();
    send({ type: "vehicle", vehicle: vehicle() });
    expect(calls).toBe(2);
    expect(stream.getSnapshot().data.vehicles).toHaveLength(1);
  });

  it("reconnects with increasing delays and keeps the data meanwhile", () => {
    const { stream, sockets, advance, last, sendSnapshot } = harness();
    stream.start();
    sendSnapshot();
    for (const delay of [500, 1000, 2000]) {
      const before = sockets.length;
      last().handlers.onClose(1006);
      expect(stream.getSnapshot().status).toBe("reconnecting");
      advance(delay - 1);
      expect(sockets).toHaveLength(before);
      advance(1);
      expect(sockets).toHaveLength(before + 1);
    }
    expect(stream.getSnapshot().data.vehicles).toHaveLength(1);
    sendSnapshot();
    expect(stream.getSnapshot().status).toBe("live");
    last().handlers.onClose(1013);
    advance(500);
    expect(sockets).toHaveLength(5);
  });

  it("stops retrying when the line does not exist", () => {
    const { stream, sockets, advance, last } = harness();
    stream.start();
    last().handlers.onClose(4404);
    advance(60_000);
    stream.start();
    stream.restart();
    expect(stream.getSnapshot().status).toBe("unknown-line");
    expect(sockets).toHaveLength(1);
  });

  it("treats a long silence as a lost connection", () => {
    const { stream, sockets, advance, sendSnapshot } = harness();
    stream.start();
    sendSnapshot();
    advance(SILENCE_LIMIT_MS);
    expect(stream.getSnapshot().status).toBe("reconnecting");
    expect(sockets[0]?.closed).toBe(true);
  });

  it("can be restarted at once when the network returns", () => {
    const { stream, sockets, sendSnapshot } = harness();
    stream.start();
    sendSnapshot();
    stream.interrupt();
    stream.restart();
    expect(sockets).toHaveLength(2);
  });

  it("leaves no timer or socket behind when stopped, and can start again", () => {
    const { stream, sockets, pending } = harness();
    stream.start();
    stream.stop();
    expect(pending.size).toBe(0);
    expect(sockets[0]?.closed).toBe(true);
    stream.start();
    expect(sockets).toHaveLength(2);
  });

  it("ignores messages that are not JSON objects", () => {
    const { stream, last } = harness();
    stream.start();
    last().handlers.onMessage("nope");
    last().handlers.onMessage("7");
    expect(stream.getSnapshot().status).toBe("connecting");
  });
});

describe("reconnectDelayMs", () => {
  it("stays between half a second and fifteen seconds", () => {
    expect(reconnectDelayMs(0, 1)).toBe(500);
    expect(reconnectDelayMs(20, 0)).toBe(15_000);
    expect(reconnectDelayMs(20, 1)).toBe(10_500);
  });
});
