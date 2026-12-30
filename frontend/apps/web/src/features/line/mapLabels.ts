/** Which names the map writes. */
import type { LineSummary } from "@yaviene/client";
import type { MapModel } from "./mapModel";
import { placeLabels, type LabelRequest, type PlacedLabel } from "./placeLabels";
import { toPanel, type Box, type Frame, type View } from "./view";

/** The words "Norte" and "Sur", which no name may cover. */
function compassBoxes({ width, height }: Frame["panel"]): Box[] {
  const left = width / 2 - 32;
  const right = width / 2 + 32;
  return [
    { left, right, top: 0, bottom: 28 },
    { left, right, top: height - 28, bottom: height },
  ];
}

export function mapLabels(
  line: LineSummary,
  model: MapModel,
  view: View,
  frame: Frame,
  selectedId: string | null,
): PlacedLabel[] {
  const chosen = model.stops.find((stop) => stop.id === selectedId);
  const terminals: LabelRequest[] = [
    { id: "north", name: line.northTerminal, at: model.north, grows: "up", required: true },
    { id: "south", name: line.southTerminal, at: model.south, grows: "down", required: true },
  ];
  const requests: LabelRequest[] = [
    ...(chosen ? [{ ...chosen, grows: "both" as const, chosen: true, required: true }] : []),
    ...terminals.filter((terminal) => terminal.name !== chosen?.name),
  ];
  return placeLabels(
    requests.map((request) => ({ ...request, at: toPanel(view, request.at, frame) })),
    frame.panel,
    compassBoxes(frame.panel),
  );
}
