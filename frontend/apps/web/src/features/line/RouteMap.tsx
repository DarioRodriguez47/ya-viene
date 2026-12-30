import type { LineDirection, LineSummary, Vehicle } from "@yaviene/client";
import { DIRECTION_WORD } from "../../shared/labels";
import { BusShape } from "./BusShape";
import { fitPath, type Point } from "./projection";
import { textWidth, wrapLabel } from "./routeLabels";
import styles from "./RouteMap.module.css";

const FONT_SIZE = 28;
const LINE_HEIGHT = 32;
const GAP = 26;
const PADDING = 12;

interface LabelProps {
  readonly name: string;
  readonly at: Point;
  readonly mapWidth: number;
  /** Where the lines sit: above the point, below it or around it. */
  readonly grows: "up" | "down" | "both";
  readonly chosen?: boolean;
}

/** Beside its point, on the side with more room, so that nothing is cut. */
function Label({ name, at, mapWidth, grows, chosen = false }: LabelProps) {
  const side = at.x > mapWidth / 2 ? -1 : 1;
  const room = (side === 1 ? mapWidth - at.x : at.x) - GAP - PADDING;
  const lines = wrapLabel(name, room, FONT_SIZE);
  const x = at.x + side * GAP;
  const extra = (lines.length - 1) * LINE_HEIGHT;
  const first = at.y - { up: extra, down: 0, both: extra / 2 }[grows];
  const width = Math.max(...lines.map((line) => textWidth(line, FONT_SIZE))) + 2 * PADDING;

  return (
    <g>
      {chosen && (
        <rect
          className={styles.tag}
          x={side === 1 ? x - PADDING : x + PADDING - width}
          y={first - LINE_HEIGHT / 2 - PADDING / 2}
          width={width}
          height={lines.length * LINE_HEIGHT + PADDING}
          rx={10}
        />
      )}
      <text className={styles.label} textAnchor={side === 1 ? "start" : "end"} fontSize={FONT_SIZE}>
        {lines.map((line, index) => (
          <tspan key={line} x={x} y={first + index * LINE_HEIGHT} dominantBaseline="central">
            {line}
          </tspan>
        ))}
      </text>
    </g>
  );
}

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
  const terminals = [
    { name: line.northTerminal, point: north, grows: "up" },
    { name: line.southTerminal, point: south, grows: "down" },
  ] as const;

  return (
    <figure className={styles.figure} data-system={line.system}>
      <figcaption className={styles.title}>
        <h2>Trazado</h2>
      </figcaption>
      <div className={styles.canvas}>
        <p className={styles.compass}>Norte</p>
        <svg
          className={styles.map}
          viewBox={`0 0 ${width} ${height}`}
          role="img"
          aria-label={`Trazado real de la línea ${line.code} hacia el ${DIRECTION_WORD[route.direction]}`}
        >
          <polyline className={styles.route} points={points.map(({ x, y }) => `${x},${y}`).join(" ")} />
          {route.stops.map((stop) => {
            const { x, y } = project(stop.longitude, stop.latitude);
            return <circle key={stop.id} className={styles.stop} cx={x} cy={y} r={6} />;
          })}
          {terminals.map(({ name, point, grows }) => (
            <g key={grows}>
              <circle className={styles.terminal} cx={point.x} cy={point.y} r={11} />
              {selected?.name !== name && <Label name={name} at={point} mapWidth={width} grows={grows} />}
            </g>
          ))}
          {at && <circle className={styles.selected} cx={at.x} cy={at.y} r={16} />}
          {vehicles
            .filter((vehicle) => vehicle.direction === route.direction)
            .map((vehicle) => {
              const { x, y } = project(vehicle.longitude, vehicle.latitude);
              return (
                <g
                  key={vehicle.vehicleId}
                  className={styles.bus}
                  style={{ transform: `translate(${x}px, ${y}px)` }}
                >
                  <g transform="scale(2)">
                    <BusShape code={line.code} direction={route.direction} />
                  </g>
                </g>
              );
            })}
          {at && selected && <Label name={selected.name} at={at} mapWidth={width} grows="both" chosen />}
        </svg>
        <p className={styles.compass}>Sur</p>
      </div>
    </figure>
  );
}
