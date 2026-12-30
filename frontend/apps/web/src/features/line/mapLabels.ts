/** Which names the map writes. */
import type { LineSummary } from "@yaviene/client";
import type { MapModel } from "./mapModel";
import { placeLabels, type LabelRequest, type PlacedLabel } from "./placeLabels";
import type { Point } from "./projection";
import { isWholeLine, toPanel, type Box, type Frame, type View } from "./view";

/** Below this width the stops in view are named, not only the terminals. */
export const NAMES_METERS = 2_500;

const distance = (a: Point, b: Point) => Math.hypot(a.x - b.x, a.y - b.y);

/** The words "Norte" and "Sur", which no name may cover. */
function compassBoxes({ width, height, textScale = 1 }: Frame["panel"]): Box[] {
  const left = width / 2 - 32 * textScale;
  const right = width / 2 + 32 * textScale;
  const tall = 28 * textScale;
  return [
    { left, right, top: 0, bottom: tall },
    { left, right, top: height - tall, bottom: height },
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
  const close = view.width <= NAMES_METERS * model.unitsPerMeter && !isWholeLine(view, frame);
  // The nearest to the chosen stop wins the room, or the nearest to the middle of the panel.
  const centre = chosen?.at ?? view;
  const others: LabelRequest[] = close
    ? model.stops
        .filter((stop) => stop.id !== chosen?.id)
        .sort((a, b) => distance(a.at, centre) - distance(b.at, centre))
        .map((stop) => ({ ...stop, grows: "both" as const }))
    : [
        { id: "north", name: line.northTerminal, at: model.north, grows: "up" as const, required: true },
        { id: "south", name: line.southTerminal, at: model.south, grows: "down" as const, required: true },
      ].filter((terminal) => terminal.name !== chosen?.name);
  const requests: LabelRequest[] = [
    ...(chosen ? [{ ...chosen, grows: "both" as const, chosen: true, required: true }] : []),
    ...others,
  ];
  const { width, height } = frame.panel;
  return placeLabels(
    requests
      .map((request) => ({ ...request, at: toPanel(view, request.at, frame) }))
      .filter(({ at }) => at.x >= 0 && at.x <= width && at.y >= 0 && at.y <= height),
    frame.panel,
    compassBoxes(frame.panel),
  );
}
