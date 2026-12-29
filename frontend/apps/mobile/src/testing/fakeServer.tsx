import { act, render } from "@testing-library/react-native";
import type { LiveMessage, SocketHandlers } from "@yaviene/client";
import type { ReactElement } from "react";
import { AppState, type AppStateStatus } from "react-native";
import { SafeAreaProvider } from "react-native-safe-area-context";
import { createServices } from "../shared/createServices";
import type { Locator } from "../shared/locator";
import { ServicesProvider } from "../shared/services";
import type { KeyValueStore } from "../shared/storage";
import { LINE } from "./fixtures";
import { memoryStore } from "./memoryStore";

interface FakeSocket {
  readonly url: string;
  readonly handlers: SocketHandlers;
  closed: boolean;
}

interface Options {
  readonly online?: boolean;
  readonly store?: KeyValueStore;
  readonly locator?: Locator;
}

/** The back end as the app sees it: REST answers and sockets the test drives by hand. */
export function fakeServer(options: Options = {}) {
  const { online = true, store = memoryStore() } = options;
  const locator = options.locator ?? { locate: async () => ({ kind: "denied" as const }) };
  const sockets: FakeSocket[] = [];
  const requests: string[] = [];
  const answers: Record<string, unknown> = {
    "http://ya.test/api/network/v1/lines": [LINE],
    "http://ya.test/api/network/v1/lines/trole-c1": LINE,
  };

  const services = createServices({
    serverUrl: "http://ya.test/",
    store,
    locator,
    fetch: async (url) => {
      requests.push(url);
      if (!online) throw new TypeError("Network request failed");
      const body = answers[url.split("?")[0] ?? ""];
      return {
        ok: body !== undefined,
        status: body === undefined ? 404 : 200,
        headers: { get: () => null },
        json: async () => body,
      };
    },
    openSocket: (url, handlers) => {
      const socket = { url, handlers, closed: false };
      sockets.push(socket);
      return { close: () => (socket.closed = true) };
    },
  });

  const open = () => sockets.filter((socket) => !socket.closed);

  return {
    services,
    store,
    answers,
    requests,
    sockets,
    open,
    send: (message: LiveMessage) =>
      act(() => open().forEach((socket) => socket.handlers.onMessage(JSON.stringify(message)))),
    drop: () => act(() => open().forEach((socket) => socket.handlers.onClose(1006))),
  };
}

const METRICS = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 0, left: 0, right: 0, bottom: 0 },
};

export function renderWith(server: ReturnType<typeof fakeServer>, screen: ReactElement) {
  return render(screen, {
    wrapper: ({ children }) => (
      <SafeAreaProvider initialMetrics={METRICS}>
        <ServicesProvider value={server.services}>{children}</ServicesProvider>
      </SafeAreaProvider>
    ),
  });
}

/** Lets a test send the app to the background and bring it back. */
export function controlAppState() {
  const listeners = new Set<(state: AppStateStatus) => void>();
  const spy = jest.spyOn(AppState, "addEventListener").mockImplementation((_type, listener) => {
    listeners.add(listener);
    return { remove: () => listeners.delete(listener) } as ReturnType<
      typeof AppState.addEventListener
    >;
  });
  const set = (state: AppStateStatus) => {
    AppState.currentState = state;
    listeners.forEach((listener) => listener(state));
  };
  set("active");
  return { set: (state: AppStateStatus) => act(() => set(state)), restore: () => spy.mockRestore() };
}
