import { formatRange, type StopArrival } from "@yaviene/client";
import styles from "./ArrivalList.module.css";

const RULER_MS = 30 * 60_000;
const TICKS = ["ahora", "10", "20", "30 min"];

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

interface ArrivalListProps {
  readonly arrivals: readonly StopArrival[];
  readonly now: number;
}

export function ArrivalList({ arrivals, now }: ArrivalListProps) {
  return (
    <div>
      <ol className={styles.list} aria-label="Próximos buses, del más cercano al más lejano">
        {arrivals.map((arrival) => (
          <li key={arrival.vehicleId} className={styles.arrival}>
            <span className={styles.range}>{formatRange(arrival)}</span>
            <RulerBar arrival={arrival} now={now} />
          </li>
        ))}
      </ol>
      <p className={styles.scale} aria-hidden="true">
        {TICKS.map((tick) => (
          <span key={tick}>{tick}</span>
        ))}
      </p>
    </div>
  );
}
