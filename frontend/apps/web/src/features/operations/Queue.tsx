import type { Pipeline } from "@yaviene/client";
import styles from "./Queue.module.css";
import section from "./Section.module.css";

const GROUP_WORD: Record<Pipeline["consumers"][number]["group"], string> = {
  tracking: "Seguimiento",
  arrivals: "Llegadas",
};

export function Queue({ consumers }: { readonly consumers: Pipeline["consumers"] }) {
  return (
    <section className={section.section} aria-labelledby="queue-title">
      <h2 id="queue-title" className={section.title}>
        Cola de cada consumidor
      </h2>
      <table className={`${section.table} ${section.figures} ${styles.table}`} aria-labelledby="queue-title">
        <thead>
          <tr>
            <th scope="col">Consumidor</th>
            <th scope="col">Atraso</th>
            <th scope="col">Sin confirmar</th>
          </tr>
        </thead>
        <tbody>
          {consumers.map(({ group, lag, pending }) => (
            <tr key={group}>
              <th scope="row">{GROUP_WORD[group]}</th>
              <td data-label="Atraso">{lag}</td>
              <td data-label="Sin confirmar">{pending}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
