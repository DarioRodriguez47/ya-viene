import { act, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { snapshot, VILLAFLORA } from "../testing/fixtures";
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
