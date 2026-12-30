import { formatRange, type StopArrival } from "@yaviene/client";
import styles from "./ArrivalList.module.css";
import { useStickyRoom } from "./useStickyRoom";

const RULER_MS = 30 * 60_000;
const TICKS = ["0", "10", "20", "30 min"];

const share = (ms: number) => Math.min(100, Math.max(0, (ms / RULER_MS) * 100));

/** Each arrival is a stretch of the next half hour: the wider the bar, the less certain. */
function RulerBar({ arrival, now }: { readonly arrival: StopArrival; readonly now: number }) {
  const left = Math.min(share(arrival.earliestAt - now), 98);
  const width = Math.max(share(arrival.latestAt - now) - left, 2);
  return (
    <span className={styles.ruler} aria-hidden="true">
      <span className={styles.bar} style={{ left: `${left}%`, width: `${width}%` }} />
    </span>
  );
}

/** The numbers are drawn by CSS, so an arrival's text stays just its range. */
function Scale() {
  return (
    <span className={styles.scale} aria-hidden="true">
      {TICKS.map((tick) => (
        <span key={tick} data-tick={tick} />
      ))}
    </span>
  );
}

interface ArrivalListProps {
  readonly arrivals: readonly StopArrival[];
  readonly now: number;
  /** Set when the data is old: the time it was received. */
  readonly staleSince: string | null;
}

export function ArrivalList({ arrivals, now, staleSince }: ArrivalListProps) {
  const nextRef = useStickyRoom();
  return (
    <div className={styles.arrivals}>
      <ol className={styles.list} aria-label="Próximos buses, del más cercano al más lejano">
        {arrivals.map((arrival, index) => (
          <li
            key={arrival.vehicleId}
            ref={index === 0 ? nextRef : undefined}
            className={index === 0 ? styles.next : styles.later}
            data-stale={(index === 0 && staleSince !== null) || undefined}
          >
            {index === 0 && (
              <span
                className={styles.label}
                data-label={staleSince === null ? "Próximo bus" : `Dato de las ${staleSince}`}
              />
            )}
            <span className={styles.range}>{formatRange(arrival)}</span>
            <RulerBar arrival={arrival} now={now} />
            {index === 0 && <Scale />}
          </li>
        ))}
      </ol>
    </div>
  );
}
