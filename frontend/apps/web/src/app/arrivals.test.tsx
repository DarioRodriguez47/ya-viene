import { act, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { bus, snapshot, VILLAFLORA } from "../testing/fixtures";
import { renderApp } from "../testing/renderApp";

const URL = `/linea/trole-c1?parada=${VILLAFLORA}`;

async function openStop(url = URL) {
  const app = renderApp({ url });
  await screen.findByRole("combobox", { name: "Tu parada" });
  return app;
}

const ranges = () =>
  within(screen.getByRole("list", { name: /Próximos buses/ }))
    .getAllByRole("listitem")
    .map((item) => item.textContent);

describe("arrivals at a stop", () => {
  it("shows each bus as a range, nearest first", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[720, 1000], [250, 350]]));
    expect(ranges()).toEqual(["4 a 6 min", "12 a 17 min"]);
    expect(screen.getByTestId("announcement").textContent).toBe(
      "Villaflora: próximo bus entre 4 y 6 minutos.",
    );
  });

  it("says Llegando when the bus is at the stop", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[-20, 40]]));
    expect(ranges()).toEqual(["Llegando"]);
  });

  it("says when no bus is coming and offers the other direction", async () => {
    const { socket, user, location } = await openStop();
    socket.send(snapshot([]));
    expect(screen.getByText("Ningún bus viene hacia esta parada.")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Ver hacia el sur" }));
    expect(location()).toContain("sentido=sur&parada=trole-c1%3Asouthbound%3Avillaflora");
  });

  it("chooses the stop from the list", async () => {
    const { user, location } = await openStop("/linea/trole-c1");
    expect(screen.getByText(/Elige tu parada aquí/)).toBeTruthy();
    await user.selectOptions(screen.getByRole("combobox"), VILLAFLORA);
    expect(location()).toContain("parada=trole-c1%3Anorthbound%3Avillaflora");
  });

  it("keeps the data with its time while disconnected and recovers", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[250, 350]]));
    vi.useFakeTimers({ shouldAdvanceTime: true });
    socket.drop();
    await act(() => vi.advanceTimersByTimeAsync(100));
    expect(screen.getByText("Sin conexión.")).toBeTruthy();
    expect(screen.getByText(/Ves los datos de las \d\d:\d\d/)).toBeTruthy();
    expect(ranges()).toHaveLength(1);
    await act(() => vi.advanceTimersByTimeAsync(10_000));
    socket.send(snapshot([[250, 350]]));
    expect(screen.queryByText("Sin conexión.")).toBeNull();
  });
});

const label = () => document.querySelector("[data-label]")?.getAttribute("data-label");

describe("the states of the arrivals block", () => {
  it("asks for a stop", async () => {
    await openStop("/linea/trole-c1");
    expect(screen.getByText("Elige tu parada")).toBeTruthy();
    expect(screen.queryByRole("list", { name: /Próximos buses/ })).toBeNull();
  });

  it("says it is searching until data arrives", async () => {
    await openStop();
    expect(screen.getByText("Buscando buses")).toBeTruthy();
  });

  it("presents the first bus as the next one, on a scale from 0", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[250, 350]]));
    expect(label()).toBe("Próximo bus");
    const ticks = [...document.querySelectorAll("[data-tick]")].map((tick) => tick.getAttribute("data-tick"));
    expect(ticks).toEqual(["0", "10", "20", "30 min"]);
  });

  it("starts the bar at 0 when the bus is at the stop", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[-20, 40]]));
    const item = within(screen.getByRole("list", { name: /Próximos buses/ })).getByRole("listitem");
    expect(item.querySelector<HTMLElement>("[style]")?.style.left).toBe("0%");
  });

  it("titles the block when no bus is coming", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([]));
    expect(screen.getByText("Ningún bus en camino")).toBeTruthy();
  });

  it("marks the last range as old, with its time, when the connection drops", async () => {
    const { socket } = await openStop();
    socket.send(snapshot([[250, 350]]));
    socket.drop();
    expect(label()).toMatch(/^Dato de las \d\d:\d\d$/);
    expect(document.querySelector("li[data-stale]")).toBeTruthy();
    expect(ranges()).toEqual(["4 a 6 min"]);
  });

  it("says Sin conexión when it drops before any data", async () => {
    const { socket } = await openStop();
    socket.drop();
    expect(screen.getByText("Sin conexión")).toBeTruthy();
    expect(screen.queryByText("Buscando buses")).toBeNull();
  });
});

const overview = () => screen.getByRole("list", { name: "Dónde está cada bus" });
const places = () => within(overview()).getAllByRole("listitem").map((item) => item.lastChild?.textContent);
const withBuses = (...meters: number[]) => ({
  ...snapshot(),
  vehicles: meters.map((at, index) => bus(`C1-${index + 1}`, at)),
});

describe("the overview when no stop is chosen", () => {
  it("lists the buses of the direction, north to south, between which stops each one is", async () => {
    const { socket } = await openStop("/linea/trole-c1");
    const southbound = { ...bus("C1-9", 500), direction: "southbound" } as const;
    const message = withBuses(400, 1500, 1000);
    socket.send({ ...message, vehicles: [...message.vehicles, southbound] });
    expect(screen.getByRole("heading", { name: "3 buses hacia el norte" })).toBeTruthy();
    expect(places()).toEqual([
      "Entre Villaflora y El Labrador",
      "En Villaflora",
      "Entre El Recreo y Villaflora",
    ]);
    expect(within(overview()).queryByRole("button")).toBeNull();
    expect(overview().closest("[aria-live], [role=status]")).toBeNull();
  });

  it("names the stretch in the order a southbound bus travels it", async () => {
    const { socket } = await openStop("/linea/trole-c1?sentido=sur");
    socket.send({ ...snapshot(), vehicles: [{ ...bus("C1-9", 500), direction: "southbound" }] });
    expect(screen.getByRole("heading", { name: "1 bus hacia el sur" })).toBeTruthy();
    expect(places()).toEqual(["Entre El Labrador y Villaflora"]);
  });

  it("says when there is no bus in this direction", async () => {
    const { socket } = await openStop("/linea/trole-c1");
    socket.send(snapshot([]));
    expect(screen.getByText("Ningún bus en este sentido")).toBeTruthy();
  });

  it("claims nothing before data arrives", async () => {
    await openStop("/linea/trole-c1");
    expect(screen.queryByText("Ningún bus en este sentido")).toBeNull();
    expect(screen.queryByRole("list", { name: "Dónde está cada bus" })).toBeNull();
  });

  it("says how old the positions are when the connection drops", async () => {
    const { socket } = await openStop("/linea/trole-c1");
    socket.send(withBuses(400));
    socket.drop();
    expect(screen.getByText(/^Posiciones de las \d\d:\d\d$/)).toBeTruthy();
    expect(places()).toHaveLength(1);
  });
});

describe("a stop without a prediction", () => {
  it("says it is calculating while a bus has not passed the stop", async () => {
    const { socket } = await openStop();
    socket.send(withBuses(400));
    expect(screen.getByText("Calculando la llegada")).toBeTruthy();
    expect(screen.queryByText("Ningún bus en camino")).toBeNull();
    expect(screen.getByTestId("announcement").textContent).toBe("Villaflora: calculando la llegada.");
  });

  it("says no bus is coming once they have all passed it", async () => {
    const { socket } = await openStop();
    socket.send(withBuses(1500));
    expect(screen.getByText("Ningún bus en camino")).toBeTruthy();
    expect(screen.getByTestId("announcement").textContent).toBe("Villaflora: ningún bus en camino.");
  });
});

describe("the tab title", () => {
  it("says the line and the chosen stop", async () => {
    await openStop();
    expect(document.title).toBe("C1 · Villaflora | Ya viene");
  });

  it("says the line and direction with no stop, and the operations page", async () => {
    const { user } = await openStop("/linea/trole-c1");
    expect(document.title).toBe("C1 hacia el norte | Ya viene");
    await user.click(screen.getByRole("link", { name: "Operación" }));
    expect(document.title).toBe("Operación | Ya viene");
  });
});
