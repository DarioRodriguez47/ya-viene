import {
  HttpClient,
  LineStream,
  NetworkApi,
  webSocketOpener,
  type Fetch,
  type OpenSocket,
} from "@yaviene/client";
import { Catalog } from "./catalog";
import { LineFeeds } from "./feeds";
import type { Locator } from "./locator";
import { SavedStops } from "./savedStops";
import type { Services } from "./services";
import type { KeyValueStore } from "./storage";

const TIMEOUT_MS = 8_000;

// AbortSignal.timeout does not exist in React Native.
const timedFetch: Fetch = async (url, init) => {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    return await fetch(url, { ...init, signal: controller.signal });
  } finally {
    clearTimeout(timer);
  }
};

interface Outside {
  readonly serverUrl: string;
  readonly store: KeyValueStore;
  readonly locator: Locator;
  readonly fetch?: Fetch;
  readonly openSocket?: OpenSocket;
}

export function createServices(outside: Outside): Services {
  const { serverUrl, store, locator, fetch: request = timedFetch } = outside;
  const openSocket = outside.openSocket ?? webSocketOpener((url) => new WebSocket(url));
  const base = serverUrl.replace(/\/+$/, "");
  const socketBase = `${base.replace(/^http/, "ws")}/api/live`;

  const network = new NetworkApi(new HttpClient(`${base}/api/network`, request));

  return {
    network,
    locator,
    catalog: new Catalog(network, store),
    saved: new SavedStops(store),
    feeds: new LineFeeds(
      (lineId) =>
        new LineStream({
          url: `${socketBase}/v1/lines/${encodeURIComponent(lineId)}/stream`,
          openSocket,
          now: Date.now,
          random: Math.random,
          timers: {
            set: (callback, delayMs) => setTimeout(callback, delayMs),
            clear: (handle) => clearTimeout(handle as ReturnType<typeof setTimeout>),
          },
        }),
      store,
    ),
    now: Date.now,
  };
}
