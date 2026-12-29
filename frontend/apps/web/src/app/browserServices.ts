import {
  ArrivalsApi,
  HttpClient,
  LineStream,
  NetworkApi,
  OperationsApi,
  webSocketOpener,
  type Fetch,
} from "@yaviene/client";
import type { Services } from "../shared/services";

const TIMEOUT_MS = 8_000;

const timedFetch: Fetch = (url, init) =>
  fetch(url, { ...init, signal: AbortSignal.timeout(TIMEOUT_MS) });

/** APIs and the stream live on the same origin as the page, behind the edge proxy. */
export function createBrowserServices(location: Pick<Location, "protocol" | "host">): Services {
  const socketBase = `${location.protocol === "https:" ? "wss:" : "ws:"}//${location.host}/api/live`;
  const openSocket = webSocketOpener((url) => new WebSocket(url));
  const api = (name: string) => new HttpClient(`/api/${name}`, timedFetch);

  return {
    network: new NetworkApi(api("network")),
    arrivals: new ArrivalsApi(api("arrivals")),
    operations: new OperationsApi(api("live")),
    createLineStream: (lineId) =>
      new LineStream({
        url: `${socketBase}/v1/lines/${encodeURIComponent(lineId)}/stream`,
        openSocket,
        now: Date.now,
        random: Math.random,
        timers: {
          set: (callback, delayMs) => window.setTimeout(callback, delayMs),
          clear: (handle) => window.clearTimeout(handle as number),
        },
      }),
  };
}
