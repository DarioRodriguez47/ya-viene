import type { LineDirection, LineSummary, Vehicle } from "@yaviene/client";
import { DIRECTION_WORD } from "../../shared/labels";
import { fitPath } from "./projection";
import styles from "./RouteMap.module.css";

interface RouteMapProps {
  readonly line: LineSummary;
  readonly route: LineDirection;
  readonly vehicles: readonly Vehicle[];
  readonly selectedId: string | null;
}

/** The real geometry of the line, with no map underneath. */
export function RouteMap({ line, route, vehicles, selectedId }: RouteMapProps) {
  const { width, height, project } = fitPath(route.path);
  const points = route.path.map(([longitude = 0, latitude = 0]) => project(longitude, latitude));
  const selected = route.stops.find((stop) => stop.id === selectedId);
  const at = selected && project(selected.longitude, selected.latitude);
  const north = points.reduce((best, point) => (point.y < best.y ? point : best));
  const south = points.reduce((best, point) => (point.y > best.y ? point : best));
  // The label goes to whichever side of the route has more room.
  const side = at && at.x > width / 2 ? -1 : 1;

  return (
    <figure className={styles.figure} data-system={line.system}>
      <svg
        className={styles.map}
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Trazado real de la línea ${line.code} hacia el ${DIRECTION_WORD[route.direction]}`}
      >
        <polyline className={styles.route} points={points.map(({ x, y }) => `${x},${y}`).join(" ")} />
        {route.stops.map((stop) => {
          const { x, y } = project(stop.longitude, stop.latitude);
          return <circle key={stop.id} className={styles.stop} cx={x} cy={y} r={5} />;
        })}
        <text className={styles.terminal} x={north.x} y={north.y - 22} textAnchor="middle">
          {line.northTerminal}
        </text>
        <text className={styles.terminal} x={south.x} y={south.y + 42} textAnchor="middle">
          {line.southTerminal}
        </text>
        {vehicles
          .filter((vehicle) => vehicle.direction === route.direction)
          .map((vehicle) => {
            const { x, y } = project(vehicle.longitude, vehicle.latitude);
            return (
              <rect
                key={vehicle.vehicleId}
                className={styles.bus}
                x={-11}
                y={-11}
                width={22}
                height={22}
                style={{ transform: `translate(${x}px, ${y}px)` }}
              />
            );
          })}
        {at && selected && (
          <g>
            <circle className={styles.selected} cx={at.x} cy={at.y} r={16} />
            <text
              className={styles.label}
              x={at.x + side * 28}
              y={at.y + 10}
              textAnchor={side === 1 ? "start" : "end"}
            >
              {selected.name}
            </text>
          </g>
        )}
      </svg>
    </figure>
  );
}
