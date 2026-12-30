import type { Direction, LineSummary, Stop, Vehicle } from "@yaviene/client";
import { useRef, type CSSProperties } from "react";
import { BusShape } from "./BusShape";
import styles from "./Thread.module.css";
import { northFirst, placeBuses, stopsWithBus } from "./threadLayout";
import { useKeepVisible } from "./useKeepVisible";

interface ThreadProps {
  readonly line: LineSummary;
  readonly direction: Direction;
  readonly stops: readonly Stop[];
  readonly vehicles: readonly Vehicle[];
  readonly selectedId: string | null;
  onSelect(stopId: string): void;
}

export function Thread({ line, direction, stops, vehicles, selectedId, onSelect }: ThreadProps) {
  const scroller = useRef<HTMLDivElement>(null);
  useKeepVisible(scroller, selectedId);
  const rows = northFirst(direction, stops);
  const buses = placeBuses(vehicles, direction, stops);
  const near = stopsWithBus(buses, rows);

  return (
    <fieldset className={styles.thread} data-system={line.system}>
      <legend className="sr-only">Paradas, de norte a sur</legend>
      <h2 className={styles.title}>Recorrido</h2>
      <p className="sr-only">
        {near.length ? `Hay buses cerca de: ${near.join(", ")}.` : "No hay buses en este sentido."}
      </p>
      <div className={styles.scroller} ref={scroller}>
        <div className={styles.track} style={{ "--rows": rows.length } as CSSProperties}>
          <ol className={styles.stops}>
            {rows.map((stop) => (
              <li key={stop.id}>
                <label className={styles.stop}>
                  <input
                    type="radio"
                    name="stop"
                    className={styles.radio}
                    value={stop.id}
                    checked={stop.id === selectedId}
                    onChange={() => onSelect(stop.id)}
                  />
                  <span className={styles.dot} aria-hidden="true" />
                  <span className={styles.name}>{stop.name}</span>
                  {stop.id === selectedId && (
                    <span className={styles.tag} aria-hidden="true">
                      Tu parada
                    </span>
                  )}
                </label>
              </li>
            ))}
          </ol>
          <div className={styles.buses} aria-hidden="true">
            {buses.map((bus) => (
              <div
                key={bus.vehicleId}
                className={styles.position}
                style={{ transform: `translateY(${((bus.row + 0.5) / rows.length) * 100}%)` }}
              >
                <span
                  className={styles.bus}
                  data-testid="thread-bus"
                  style={{ "--lane": bus.lane } as CSSProperties}
                >
                  <svg viewBox="-12 -13 24 26">
                    <BusShape code={line.code} direction={direction} />
                  </svg>
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </fieldset>
  );
}
