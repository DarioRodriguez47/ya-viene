import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LineStream, type Line, type SocketHandlers } from "@yaviene/client";
import { act, render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router";
import { vi } from "vitest";
import { App } from "../app/App";
import { ServicesProvider, type Services } from "../shared/services";
import { LINE, PIPELINE, SUMMARY } from "./fixtures";

interface Options {
  readonly url?: string;
  readonly line?: Line;
  readonly services?: Partial<Services>;
}

/** Renders the whole app over fake services; `socket` plays the live server. */
export function renderApp({ url = "/", line = LINE, services = {} }: Options = {}) {
  let handlers: SocketHandlers | null = null;
  let location = "";

  const fakes: Services = {
    network: { listLines: async () => [SUMMARY], getLine: async () => line },
    arrivals: { getAccuracy: async () => ({ windowMinutes: 60, observedArrivals: 0, buckets: [] }) },
    operations: { getPipeline: async () => PIPELINE, crashTrackingWorker: vi.fn(async () => {}) },
    createLineStream: () =>
      new LineStream({
        url: "ws://test",
        now: Date.now,
        random: () => 0,
        timers: {
          set: (callback, delayMs) => setTimeout(callback, delayMs),
          clear: (handle) => clearTimeout(handle as ReturnType<typeof setTimeout>),
        },
        openSocket: (_url, next) => {
          handlers = next;
          return { close: () => {} };
        },
      }),
    ...services,
  };

  function Probe() {
    const { pathname, search } = useLocation();
    location = pathname + search;
    return null;
  }

  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const view = render(
    <QueryClientProvider client={queryClient}>
      <ServicesProvider value={fakes}>
        <MemoryRouter initialEntries={[url]}>
          <App />
          <Probe />
        </MemoryRouter>
      </ServicesProvider>
    </QueryClientProvider>,
  );

  return {
    ...view,
    user: userEvent.setup(),
    location: () => location,
    socket: {
      send: (message: unknown) => act(() => handlers?.onMessage(JSON.stringify(message))),
      drop: () => act(() => handlers?.onClose(1006)),
    },
  };
}
