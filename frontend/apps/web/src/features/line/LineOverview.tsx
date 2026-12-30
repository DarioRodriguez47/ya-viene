import type { Direction } from "@yaviene/client";
import { DIRECTION_WORD } from "../../shared/labels";
import { BusShape } from "./BusShape";
import type { LocatedBus } from "./threadLayout";
import styles from "./LineOverview.module.css";

interface LineOverviewProps {
  readonly code: string;
  readonly direction: Direction;
  readonly buses: readonly LocatedBus[];
  /** Set when the data is old: the time it was received. */
  readonly staleSince: string | null;
}

/** The whole line at a glance. Not a live region: positions change all the time. */
export function LineOverview({ code, direction, buses, staleSince }: LineOverviewProps) {
  const count = `${buses.length} ${buses.length === 1 ? "bus" : "buses"}`;
  return (
    <div className={styles.overview}>
      <h2 className={styles.title}>
        {buses.length ? `${count} hacia el ${DIRECTION_WORD[direction]}` : "Ningún bus en este sentido"}
      </h2>
      {buses.length > 0 && <p id="bus-places">Dónde está cada bus</p>}
      {staleSince !== null && <p className={styles.stale}>Posiciones de las {staleSince}</p>}
      {buses.length > 0 && (
        // It scrolls when the buses are many, so the keyboard has to reach it.
        // eslint-disable-next-line jsx-a11y/no-noninteractive-tabindex
        <ul className={styles.list} aria-labelledby="bus-places" tabIndex={0}>
          {buses.map(({ vehicleId, place }) => (
            <li key={vehicleId}>
              <svg viewBox="-12 -13 24 26" aria-hidden="true">
                <BusShape code={code} direction={direction} />
              </svg>
              <span>{place}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
