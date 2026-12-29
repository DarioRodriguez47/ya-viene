import { fireEvent, screen } from "@testing-library/react-native";
import type { NearbyStop } from "@yaviene/client";
import { fakeServer, renderWith } from "../../testing/fakeServer";
import { LINE, VILLAFLORA } from "../../testing/fixtures";
import { memoryStore } from "../../testing/memoryStore";
import type { Fix } from "../../shared/locator";
import { LineScreen } from "../lines/LineScreen";
import { SavedScreen } from "../saved/SavedScreen";
import { NearbyScreen } from "./NearbyScreen";

const HERE: Fix = { kind: "granted", latitude: -0.24, longitude: -78.5 };
const NEARBY_URL = "http://ya.test/api/network/v1/stops/nearby";

const NEAR: NearbyStop = {
  lineId: "trole-c1",
  direction: "northbound",
  distanceMeters: 119.6,
  stop: {
    id: VILLAFLORA,
    name: "Villaflora",
    latitude: -0.24,
    longitude: -78.5,
    progressMeters: 1000,
  },
};

const nothing = () => undefined;

it("does not ask for the location until nearby stops are opened", async () => {
  const locate = jest.fn(async () => HERE);
  const server = fakeServer({ locator: { locate } });
  await renderWith(
    server,
    <SavedScreen visible onOpenStop={nothing} onNearby={nothing} onLines={nothing} />,
  );
  await screen.findByText("Todavía no guardas paradas.");

  expect(locate).not.toHaveBeenCalled();
});

it("offers nearby stops and lines on first use", async () => {
  const onNearby = jest.fn();
  const onLines = jest.fn();
  await renderWith(
    fakeServer(),
    <SavedScreen visible onOpenStop={nothing} onNearby={onNearby} onLines={onLines} />,
  );

  await fireEvent.press(await screen.findByRole("button", { name: "Paradas cercanas" }));
  await fireEvent.press(screen.getByRole("button", { name: "Elegir por línea" }));

  expect(onNearby).toHaveBeenCalled();
  expect(onLines).toHaveBeenCalled();
});

it("lists nearby stops when the location is allowed", async () => {
  const server = fakeServer({ locator: { locate: async () => HERE } });
  server.answers[NEARBY_URL] = [NEAR];
  const onOpenStop = jest.fn();
  await renderWith(server, <NearbyScreen onOpenStop={onOpenStop} onOpenLine={nothing} />);

  await fireEvent.press(
    await screen.findByRole("button", {
      name: "Villaflora, Línea C1 hacia El Labrador, a 120 metros",
    }),
  );

  expect(onOpenStop).toHaveBeenCalledWith("trole-c1", VILLAFLORA);
  expect(server.requests).toContain(`${NEARBY_URL}?latitude=-0.24&longitude=-78.5`);
  expect(screen.getByText(/Buses simulados.*OpenStreetMap/)).toBeOnTheScreen();
});

it("offers the lines when the location is denied", async () => {
  const server = fakeServer({ locator: { locate: async () => ({ kind: "denied" }) } });
  const onOpenLine = jest.fn();
  await renderWith(server, <NearbyScreen onOpenStop={nothing} onOpenLine={onOpenLine} />);

  await fireEvent.press(
    await screen.findByRole("button", { name: "Línea C1, El Recreo a El Labrador" }),
  );

  expect(screen.getByText("No tenemos permiso para ver tu ubicación.")).toBeOnTheScreen();
  expect(onOpenLine).toHaveBeenCalledWith("trole-c1");
  expect(server.requests.some((url) => url.startsWith(NEARBY_URL))).toBe(false);
});

it("offers the remembered lines when there is no signal", async () => {
  const server = fakeServer({
    online: false,
    store: memoryStore({ "network:lines": [LINE] }),
    locator: { locate: async () => HERE },
  });
  await renderWith(server, <NearbyScreen onOpenStop={nothing} onOpenLine={nothing} />);

  await screen.findByText("Sin conexión. No podemos buscar paradas cercanas.");
  expect(await screen.findByRole("button", { name: /^Línea C1/ })).toBeOnTheScreen();
  expect(screen.getByRole("button", { name: "Reintentar" })).toBeOnTheScreen();
});

it("searches again after a location failure", async () => {
  const locate = jest
    .fn<Promise<Fix>, []>()
    .mockResolvedValueOnce({ kind: "unavailable" })
    .mockResolvedValue(HERE);
  const server = fakeServer({ locator: { locate } });
  server.answers[NEARBY_URL] = [NEAR];
  await renderWith(server, <NearbyScreen onOpenStop={nothing} onOpenLine={nothing} />);

  await fireEvent.press(await screen.findByRole("button", { name: "Reintentar" }));

  expect(await screen.findByText("120 m")).toBeOnTheScreen();
});

it("chooses a stop by line and direction, north on top", async () => {
  const onOpenStop = jest.fn();
  await renderWith(fakeServer(), <LineScreen lineId="trole-c1" onOpenStop={onOpenStop} />);
  const stopNames = () =>
    screen
      .getAllByRole("button", { name: /^(El|Villa)/ })
      .map((button) => button.props.accessibilityLabel as string);

  await screen.findByRole("button", { name: "Villaflora" });
  expect(stopNames()).toEqual(["El Labrador", "Villaflora", "El Recreo"]);

  await fireEvent.press(screen.getByRole("button", { name: "Voy al sur" }));
  await fireEvent.press(screen.getByRole("button", { name: "Villaflora" }));

  expect(screen.getByLabelText("Línea C1 hacia El Recreo")).toBeOnTheScreen();
  expect(onOpenStop).toHaveBeenCalledWith("trole-c1:southbound:villaflora");
});
