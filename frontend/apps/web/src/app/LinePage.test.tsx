import { screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { bus, snapshot, VILLAFLORA } from "../testing/fixtures";
import { renderApp } from "../testing/renderApp";

const stopRadio = (name: string) => screen.findByRole("radio", { name });

describe("choosing line, direction and stop", () => {
  it("opens a shared link with the same selection", async () => {
    renderApp({ url: "/linea/trole-c1?sentido=sur&parada=trole-c1:southbound:villaflora" });
    expect((await stopRadio("Villaflora") as HTMLInputElement).checked).toBe(true);
    expect((screen.getByRole("radio", { name: "sur" }) as HTMLInputElement).checked).toBe(true);
    expect(screen.getByRole("link", { name: /C1 Trolebús Hacia El Recreo/ }).getAttribute("aria-current")).toBe("page");
  });

  it("keeps the selection in the URL, using the keyboard only", async () => {
    const { user, location } = renderApp({ url: "/linea/trole-c1" });
    await stopRadio("El Labrador");
    await user.tab();
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("link", { name: "Operación" }));
    await user.tab();
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("radio", { name: "norte" }));
    let guard = 10;
    while (!(document.activeElement as HTMLInputElement).value.includes(":") && guard--) await user.tab();
    await user.keyboard(" ");
    await user.keyboard("{ArrowDown}");
    expect(location()).toBe(`/linea/trole-c1?sentido=norte&parada=${encodeURIComponent(VILLAFLORA)}`);
  });

  it("keeps the same stop name when the direction changes", async () => {
    const { user, location } = renderApp({ url: `/linea/trole-c1?parada=${VILLAFLORA}` });
    await stopRadio("Villaflora");
    await user.click(screen.getByRole("radio", { name: "sur" }));
    expect(location()).toContain("sentido=sur&parada=trole-c1%3Asouthbound%3Avillaflora");
  });

  it("lists stops with north on top and draws the buses heading that way", async () => {
    const { socket } = renderApp();
    await stopRadio("Villaflora");
    socket.send(snapshot([[240, 360]]));
    const thread = screen.getByRole("group", { name: "Paradas, de norte a sur" });
    const names = within(thread).getAllByRole("radio").map((radio) => radio.parentElement?.textContent);
    expect(names).toEqual(["El Labrador", "Villaflora", "El Recreo"]);
    expect(within(thread).getAllByTestId("thread-bus")).toHaveLength(1);
    expect(within(thread).getByText(/Hay buses cerca de/)).toBeTruthy();
  });

  it("points the buses up going north and down going south", async () => {
    const { socket, user } = renderApp();
    await stopRadio("Villaflora");
    const southbound = { ...bus("trole-c1-02", 500), direction: "southbound" } as const;
    socket.send({ ...snapshot(), vehicles: [bus("trole-c1-01", 500), southbound] });
    const thread = screen.getByRole("group", { name: "Paradas, de norte a sur" });
    const headings = () =>
      [...document.querySelectorAll("[data-heading]")].map((mark) => mark.getAttribute("data-heading"));

    expect(within(thread).getAllByTestId("thread-bus")).toHaveLength(1);
    // The thread, the route and the overview.
    expect(headings()).toEqual(["up", "up", "up"]);
    await user.click(screen.getByRole("radio", { name: "sur" }));
    expect(headings()).toEqual(["down", "down", "down"]);
  });

  it("shows where each line is going in the chosen direction", async () => {
    const { user } = renderApp();
    await stopRadio("Villaflora");
    expect(screen.getByRole("link", { name: /C1 Trolebús Hacia El Labrador/ })).toBeTruthy();
    await user.click(screen.getByRole("radio", { name: "sur" }));
    expect(screen.getByRole("link", { name: /C1 Trolebús Hacia El Recreo/ })).toBeTruthy();
  });

  it("marks the chosen stop in the stops and in the route", async () => {
    renderApp({ url: `/linea/trole-c1?parada=${VILLAFLORA}` });
    await stopRadio("Villaflora");
    const thread = screen.getByRole("group", { name: "Paradas, de norte a sur" });
    expect(within(thread).getByText("Tu parada")).toBeTruthy();
    expect(screen.getByRole("img", { name: /Trazado real/ }).textContent).toContain("Villaflora");
  });

  it("states that buses are simulated and credits OpenStreetMap", () => {
    renderApp();
    expect(screen.getByText(/Buses simulados.*© OpenStreetMap contributors/)).toBeTruthy();
  });

  it("says when a line does not exist", async () => {
    renderApp({ url: "/linea/nada" });
    await waitFor(() => expect(screen.getByText("No encontramos esa línea.")).toBeTruthy());
  });

  it("says when the API is down", async () => {
    const down = async () => Promise.reject(new Error("down"));
    renderApp({ services: { network: { listLines: down, getLine: down } } });
    expect(await screen.findByText("No pudimos cargar las líneas.")).toBeTruthy();
  });
});
