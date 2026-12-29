import { act, fireEvent, screen } from "@testing-library/react-native";
import { controlAppState, fakeServer, renderWith } from "../../testing/fakeServer";
import { LINE, snapshot, VILLAFLORA } from "../../testing/fixtures";
import { memoryStore } from "../../testing/memoryStore";
import { SavedScreen } from "../saved/SavedScreen";
import { StopScreen } from "./StopScreen";

const NOW = Date.parse("2026-12-29T19:00:00Z");

let app: ReturnType<typeof controlAppState>;

beforeEach(() => {
  jest.useFakeTimers({ now: NOW });
  app = controlAppState();
});

afterEach(() => {
  app.restore();
  jest.useRealTimers();
});

const stopScreen = (visible = true) => (
  <StopScreen lineId="trole-c1" stopId={VILLAFLORA} visible={visible} />
);
const nothing = () => undefined;
const home = (
  <SavedScreen visible onOpenStop={nothing} onNearby={nothing} onLines={nothing} />
);

/** What the phone holds after using the app `ageSeconds` ago. */
const usedBefore = (ageSeconds: number, ranges: [number, number][]) => {
  const at = NOW - ageSeconds * 1000;
  const message = snapshot(ranges, at);
  if (message.type !== "snapshot") throw new Error("not a snapshot");
  return memoryStore({
    "network:line:trole-c1": LINE,
    "snapshot:trole-c1": {
      data: { vehicles: message.vehicles, arrivals: message.arrivals },
      clockOffsetMs: 0,
      updatedAt: at,
    },
  });
};

const wait = (ms: number) => act(() => jest.advanceTimersByTimeAsync(ms));

const savedStop = (stopId: string, name: string) =>
  ({
    stopId,
    name,
    lineId: "trole-c1",
    lineCode: "C1",
    system: "trolebus",
    direction: "northbound",
    destination: "El Labrador",
  }) as const;

it("shows the arrivals of the stop as ranges, and says the buses are simulated", async () => {
  const server = fakeServer();
  await renderWith(server, stopScreen());
  await wait(0);
  await server.send(snapshot([[240, 360]]));

  expect(screen.getByText("4 a 6 min")).toBeOnTheScreen();
  expect(screen.getByLabelText("Próximo bus entre 4 y 6 minutos")).toBeOnTheScreen();
  expect(screen.getByText(/Buses simulados.*OpenStreetMap/)).toBeOnTheScreen();
  expect(screen.queryByText(/Ves los datos/)).toBeNull();
  expect(server.open()[0]?.url).toBe("ws://ya.test/api/live/v1/lines/trole-c1/stream");
});

it("keeps a saved stop, with its next bus, when the app is opened again", async () => {
  const first = fakeServer();
  const view = await renderWith(first, stopScreen());
  await wait(0);
  await fireEvent.press(screen.getByRole("button", { name: "Guardar parada" }));
  expect(screen.getByRole("button", { name: "Quitar de mis paradas" })).toBeOnTheScreen();
  await view.unmount();

  const reopened = fakeServer({ store: first.store });
  await renderWith(reopened, home);
  await wait(0);
  await reopened.send(snapshot([[240, 360]]));

  expect(screen.getByText("Villaflora")).toBeOnTheScreen();
  expect(screen.getByText("4 a 6 min")).toBeOnTheScreen();
  expect(screen.getByText(/Buses simulados.*OpenStreetMap/)).toBeOnTheScreen();
});

it("removes a saved stop", async () => {
  const server = fakeServer();
  await renderWith(server, stopScreen());
  await wait(0);
  await fireEvent.press(screen.getByRole("button", { name: "Guardar parada" }));
  await fireEvent.press(screen.getByRole("button", { name: "Quitar de mis paradas" }));

  expect(screen.getByRole("button", { name: "Guardar parada" })).toBeOnTheScreen();
  expect(await server.store.get("saved-stops")).toBe("[]");
});

it("with no signal shows what is still valid and the time of the data", async () => {
  const store = usedBefore(180, [
    [60, 120],
    [420, 540],
  ]);
  const server = fakeServer({ online: false, store });
  await renderWith(server, stopScreen());
  await wait(0);
  await server.drop();

  expect(screen.getByText("4 a 6 min")).toBeOnTheScreen();
  expect(screen.getAllByLabelText(/^(Próximo bus|Bus siguiente)/)).toHaveLength(1);
  expect(screen.getByText("Sin conexión.")).toBeOnTheScreen();
  expect(screen.getByText("Ves los datos de las 13:57 (hace 3 min).")).toBeOnTheScreen();
});

it("shows saved stops with the time of their data when there is no signal", async () => {
  const store = usedBefore(180, [[420, 540]]);
  const server = fakeServer({ online: false, store });
  await server.services.saved.toggle(savedStop(VILLAFLORA, "Villaflora"));
  await renderWith(server, home);
  await wait(0);
  await server.drop();

  expect(screen.getByText("4 a 6 min")).toBeOnTheScreen();
  expect(screen.getByText("Sin conexión. Datos de las 13:57")).toBeOnTheScreen();
});

it("says on a saved stop whether no bus is coming or the stored ones have passed", async () => {
  const server = fakeServer({ store: usedBefore(3_600, [[60, 120]]) });
  await server.services.saved.toggle(savedStop(VILLAFLORA, "Villaflora"));
  await renderWith(server, home);
  await wait(0);
  expect(screen.getByText("Sin llegadas vigentes")).toBeOnTheScreen();

  await server.send(snapshot([]));

  expect(screen.getByText("Ningún bus en camino")).toBeOnTheScreen();
});

it("never shows expired arrivals, not even from the phone", async () => {
  const server = fakeServer({ online: false, store: usedBefore(3_600, [[60, 120]]) });
  await renderWith(server, stopScreen());
  await wait(0);
  await server.drop();

  expect(screen.queryByText(/\d min$|^Llegando/)).toBeNull();
  expect(screen.getByText("No quedan llegadas vigentes en los datos guardados.")).toBeOnTheScreen();
});

it("drops an arrival when its latest time passes", async () => {
  const server = fakeServer();
  await renderWith(server, stopScreen());
  await wait(0);
  await server.send(snapshot([[0, 30]]));
  expect(screen.getByText("Llegando")).toBeOnTheScreen();

  await wait(15_000);
  expect(screen.getByText("Llegando")).toBeOnTheScreen();
  await wait(16_000);

  expect(screen.queryByText("Llegando")).toBeNull();
});

it("still shows the last snapshot after closing and opening without signal", async () => {
  const first = fakeServer();
  const view = await renderWith(first, stopScreen());
  await wait(0);
  await first.send(snapshot([[600, 720]]));
  await view.unmount();

  const offline = fakeServer({ online: false, store: first.store });
  await renderWith(offline, stopScreen());
  await wait(0);
  await offline.drop();

  expect(screen.getByText("10 a 12 min")).toBeOnTheScreen();
  expect(screen.getByText(/Ves los datos de las 14:00/)).toBeOnTheScreen();
});

it("says so when it has never had data and there is no signal", async () => {
  const server = fakeServer({ online: false });
  await renderWith(server, stopScreen());
  await wait(0);

  expect(screen.getByText("Todavía no tenemos los datos de esta línea.")).toBeOnTheScreen();
  expect(screen.getByRole("button", { name: "Reintentar" })).toBeOnTheScreen();
});

it("closes the live connection in the background and opens another on return", async () => {
  const server = fakeServer();
  await renderWith(server, stopScreen());
  await wait(0);
  await server.send(snapshot([[600, 720]]));
  expect(server.open()).toHaveLength(1);

  await app.set("background");
  expect(server.open()).toHaveLength(0);

  await app.set("active");
  expect(server.open()).toHaveLength(1);
  expect(server.sockets).toHaveLength(2);
  expect(screen.getByText("Conectando.")).toBeOnTheScreen();
});

it("opens no connection for a screen that is not visible", async () => {
  const server = fakeServer();
  await renderWith(server, stopScreen(false));
  await wait(0);

  expect(screen.getByText("Villaflora")).toBeOnTheScreen();
  expect(server.sockets).toHaveLength(0);
});

it("shares one connection between saved stops of a line and closes it on leaving", async () => {
  const server = fakeServer();
  await server.services.saved.toggle(savedStop(VILLAFLORA, "Villaflora"));
  await server.services.saved.toggle(savedStop("trole-c1:northbound:el-recreo", "El Recreo"));
  const view = await renderWith(server, home);
  await wait(0);
  expect(server.sockets).toHaveLength(1);

  await view.unmount();

  expect(server.open()).toHaveLength(0);
});

it("on first use says there are no saved stops and opens no connection", async () => {
  const server = fakeServer();
  await renderWith(server, home);
  await wait(0);

  expect(screen.getByText("Todavía no guardas paradas.")).toBeOnTheScreen();
  expect(server.sockets).toHaveLength(0);
});
