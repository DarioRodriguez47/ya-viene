import type { Pipeline } from "@yaviene/client";
import section from "./Section.module.css";
import styles from "./Partitions.module.css";
import { WorkerSymbol } from "./WorkerSymbol";

const STATE_WORD = { normal: "Normal", orphan: "Sin dueño", affected: "Afectada" };

function stateOf(owner: string | null, affected: boolean): keyof typeof STATE_WORD {
  if (owner === null) return "orphan";
  return affected ? "affected" : "normal";
}

interface PartitionsProps {
  readonly partitions: Pipeline["partitions"];
  readonly affected: readonly number[];
}

export function Partitions({ partitions, affected }: PartitionsProps) {
  return (
    <section className={section.section} aria-labelledby="partitions-title">
      <h2 id="partitions-title" className={section.title}>
        Dueño de cada partición
      </h2>
      <table className={`${section.table} ${styles.table}`} aria-labelledby="partitions-title">
        <thead>
          <tr>
            <th scope="col">Partición</th>
            <th scope="col">Dueño</th>
            <th scope="col">Estado</th>
          </tr>
        </thead>
        <tbody>
          {partitions.map(({ partition, owner }) => {
            const state = stateOf(owner, affected.includes(partition));
            return (
              <tr key={partition} data-state={state}>
                <th scope="row">{partition}</th>
                <td>
                  {/* Keyed by owner so that a takeover is the one thing that moves. */}
                  <span key={owner} className={styles.owner}>
                    {owner === null ? (
                      "—"
                    ) : (
                      <>
                        <WorkerSymbol worker={owner} />
                        <span>{owner}</span>
                      </>
                    )}
                  </span>
                </td>
                <td className={styles.state}>{STATE_WORD[state]}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </section>
  );
}
