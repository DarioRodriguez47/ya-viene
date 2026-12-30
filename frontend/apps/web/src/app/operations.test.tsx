import { act, screen, within } from "@testing-library/react";
import { ApiError, UnreachableError, type Pipeline } from "@yaviene/client";
import { describe, expect, it, vi } from "vitest";
import { PIPELINE } from "../testing/fixtures";
import { renderApp } from "../testing/renderApp";

const orphaned: Pipeline = {
  ...PIPELINE,
  partitions: PIPELINE.partitions.map((entry) => (entry.partition % 2 ? { ...entry, owner: null } : entry)),
};

const taken: Pipeline = {
  ...PIPELINE,
  partitions: PIPELINE.partitions.map((entry) => ({ ...entry, owner: "tracking-1" })),
};

/** Operations page over an API whose answer the test can change at any moment. */
async function open({ crash = async () => {} }: { crash?: () => Promise<void> } = {}) {
  let answer: Pipeline | Error = PIPELINE;
  const view = renderApp({
    url: "/operacion",
    services: {
      operations: {
        getPipeline: async () => {
          if (answer instanceof Error) throw answer;
          return answer;
        },
        crashTrackingWorker: crash,
      },
    },
  });
  await screen.findByRole("heading", { name: "Dueño de cada partición" });
  return {
    ...view,
    respond: (next: Pipeline | Error) => {
      answer = next;
    },
  };
}

const symbolOf = (owner: string) =>
  screen.getAllByText(owner)[0]?.parentElement?.querySelector("svg")?.getAttribute("data-symbol");

const button = () => screen.getByRole<HTMLButtonElement>("button", { name: "Tumbar un worker" });
const pass = (ms: number) => act(() => vi.advanceTimersByTimeAsync(ms));

describe("operations", () => {
  it("shows status, buses, queues and owners", async () => {
    await open();
    expect(screen.getByText("Fluyendo")).toBeTruthy();
    expect(screen.getByText("12")).toBeTruthy();
    expect(screen.getByRole("row", { name: "Seguimiento 3 0" })).toBeTruthy();
    expect(screen.getAllByText("tracking-2")).toHaveLength(4);
  });

  it("keeps the symbol of each worker after a takeover", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const app = await open();
    const first = symbolOf("tracking-1");
    const second = symbolOf("tracking-2");
    expect(first).not.toBe(second);
    // The survivor now comes first on the page and must not inherit the other symbol.
    app.respond({ ...PIPELINE, partitions: PIPELINE.partitions.map((p) => ({ ...p, owner: "tracking-2" })) });
    await pass(2_000);
    expect(screen.queryByText("tracking-1")).toBeNull();
    expect(symbolOf("tracking-2")).toBe(second);
  });

  it("says that no crash has been provoked yet", async () => {
    await open();
    expect(screen.getByText("Todavía no has provocado ninguna caída.")).toBeTruthy();
    expect(screen.getAllByText("Normal")).toHaveLength(8);
  });

  it("says that the server does not answer when it never has", async () => {
    renderApp({
      url: "/operacion",
      services: {
        operations: {
          getPipeline: async () => {
            throw new UnreachableError("down");
          },
          crashTrackingWorker: async () => {},
        },
      },
    });
    expect((await screen.findByRole("alert")).textContent).toMatch(
      /El servidor no responde\. Todavía no hay datos\./,
    );
    expect(button().disabled).toBe(true);
  });

  it("marks the affected partitions and times the recovery", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const app = await open();
    await app.user.click(button());
    await pass(1_000);
    expect(screen.getByText(/Esperando a ver/)).toBeTruthy();
    app.respond(orphaned);
    await pass(2_000);
    expect(screen.getAllByText("Sin dueño")).toHaveLength(4);
    expect(screen.getByText(/Particiones afectadas: 1, 3, 5 y 7/)).toBeTruthy();
    app.respond(taken);
    await pass(3_000);
    expect(screen.getByText(/Recuperado en [34](,\d)? s/)).toBeTruthy();
    expect(screen.getAllByText("Afectada")).toHaveLength(4);
    expect(screen.getAllByText("Normal")).toHaveLength(4);
  });

  it("keeps the last data, marked as old, while the API is down", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const app = await open();
    app.respond(new UnreachableError("down"));
    await pass(2_000);
    expect(screen.getByRole("alert").textContent).toMatch(
      /El servidor no responde\. Ves datos antiguos, de las \d\d:\d\d/,
    );
    expect(screen.getByText("Fluyendo")).toBeTruthy();
    expect(button().disabled).toBe(true);
    app.respond(PIPELINE);
    await pass(2_000);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("says how many seconds to wait after a 429", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    const app = await open({
      crash: async () => {
        throw new ApiError(429, "Too soon", 12);
      },
    });
    await app.user.click(button());
    expect(await screen.findByText(/Espera 1[23] s/)).toBeTruthy();
    expect(button().disabled).toBe(true);
    expect(screen.queryByText(/Todavía no has provocado/)).toBeNull();
    await pass(14_000);
    expect(screen.queryByText(/Espera/)).toBeNull();
    expect(button().disabled).toBe(false);
  });

  it("explains that faults are disabled", async () => {
    const app = await open({
      crash: async () => {
        throw new ApiError(403, "Disabled", null);
      },
    });
    await app.user.click(button());
    expect(await screen.findByText(/desactivada en este servidor/)).toBeTruthy();
    expect(button().disabled).toBe(true);
  });

  it("explains that accuracy needs observed arrivals", async () => {
    await open();
    expect(await screen.findByText(/hace falta ver buses llegar/)).toBeTruthy();
  });

  it("shows accuracy per horizon", async () => {
    renderApp({
      url: "/operacion",
      services: {
        arrivals: {
          getAccuracy: async () => ({
            windowMinutes: 60,
            observedArrivals: 40,
            buckets: [
              {
                horizonMinutes: "3-10",
                samples: 40,
                meanAbsoluteErrorSeconds: 58.4,
                baselineErrorSeconds: 133,
                intervalCoverage: 0.81,
              },
            ],
          }),
        },
      },
    });
    const row = await screen.findByRole("row", { name: /3 a 10 min/ });
    expect(within(row).getAllByRole("cell").map((cell) => cell.textContent)).toEqual([
      "58 s",
      "133 s",
      "81 %",
      "40",
    ]);
  });
});
