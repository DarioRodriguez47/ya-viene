import type { Pipeline } from "@yaviene/client";
import styles from "./Partitions.module.css";

interface PartitionsProps {
  readonly partitions: Pipeline["partitions"];
  readonly affected: readonly number[];
}

export function Partitions({ partitions, affected }: PartitionsProps) {
  return (
    <section aria-labelledby="partitions-title">
      <h2 id="partitions-title">Dueño de cada partición</h2>
      <ol className={styles.list}>
        {partitions.map(({ partition, owner }) => (
          <li
            key={partition}
            className={styles.row}
            data-orphan={owner === null}
            data-affected={affected.includes(partition)}
          >
            <span className={styles.number}>
              <span className="sr-only">Partición </span>
              {partition}
            </span>
            {/* Keyed by owner so that a takeover is the one thing that moves. */}
            <span key={owner} className={styles.owner}>
              {owner ?? "Sin dueño"}
            </span>
            {affected.includes(partition) && <span className={styles.mark}>Afectada</span>}
          </li>
        ))}
      </ol>
    </section>
  );
}
