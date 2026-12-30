import type { LineSummary, Vehicle } from "@yaviene/client";
import { DIRECTION_WORD } from "../../shared/labels";
import { BusShape } from "./BusShape";
import { mapLabels } from "./mapLabels";
import type { MapModel } from "./mapModel";
import type { Point } from "./projection";
import { RouteLabel } from "./RouteLabel";
import styles from "./RouteMap.module.css";
import { StreetLayer } from "./Streets";
import { toDrawing, unitsPerPixel, viewBox, type Frame, type View } from "./view";

interface MapDrawingProps {
  readonly line: LineSummary;
  readonly direction: Vehicle["direction"];
  readonly model: MapModel;
  readonly view: View;
  readonly frame: Frame;
  readonly vehicles: readonly Vehicle[];
  readonly selectedId: string | null;
}

/** The drawing moves with the `viewBox`; what is inside `scale(unit)` keeps its size on screen. */
export function MapDrawing({ line, direction, model, view, frame, vehicles, selectedId }: MapDrawingProps) {
  const unit = unitsPerPixel(view, frame);
  const place = ({ x, y }: Point) => `translate(${x} ${y}) scale(${unit})`;
  const selected = model.stops.find((stop) => stop.id === selectedId);

  return (
    <svg
      className={styles.map}
      viewBox={viewBox(view, frame)}
      role="img"
      aria-label={`Trazado real de la línea ${line.code} hacia el ${DIRECTION_WORD[direction]}`}
    >
      <StreetLayer src="/map/streets.svg" project={model.project} />
      <polyline className={styles.route} points={model.path.map(({ x, y }) => `${x},${y}`).join(" ")} />
      {model.stops.map((stop) => (
        <circle key={stop.id} className={styles.stop} transform={place(stop.at)} r={3.5} />
      ))}
      <circle className={styles.terminal} transform={place(model.north)} r={5.5} />
      <circle className={styles.terminal} transform={place(model.south)} r={5.5} />
      {selected && <circle className={styles.selected} transform={place(selected.at)} r={8} />}
      {vehicles
        .filter((vehicle) => vehicle.direction === direction)
        .map((vehicle) => {
          const { x, y } = model.project(vehicle.longitude, vehicle.latitude);
          // The outer group alone carries the transition, so a change of view never slides a bus.
          return (
            <g
              key={vehicle.vehicleId}
              className={styles.bus}
              data-testid="map-bus"
              style={{ transform: `translate(${x}px, ${y}px)` }}
            >
              <g transform={`scale(${unit})`}>
                <BusShape code={line.code} direction={direction} />
              </g>
            </g>
          );
        })}
      <g transform={place(toDrawing(view, { x: 0, y: 0 }, frame))}>
        {mapLabels(line, model, view, frame, selectedId).map((label) => (
          <RouteLabel key={label.id} label={label} />
        ))}
      </g>
    </svg>
  );
}
