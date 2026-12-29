import type { Direction, LineSummary } from "@yaviene/client";
import { Link } from "react-router";
import { destinationOf } from "../../shared/labels";
import styles from "./LineSigns.module.css";

interface LineSignsProps {
  readonly lines: readonly LineSummary[];
  readonly selectedId: string;
  readonly direction: Direction;
  hrefOf(lineId: string): string;
}

/** Windshield signs: big condensed letters on one flat colour, showing where the bus is going. */
export function LineSigns({ lines, selectedId, direction, hrefOf }: LineSignsProps) {
  return (
    <nav aria-label="Líneas">
      <ul className={styles.signs}>
        {lines.map((line) => (
          <li key={line.id}>
            <Link
              to={hrefOf(line.id)}
              className={styles.sign}
              data-system={line.system}
              aria-current={line.id === selectedId ? "page" : undefined}
            >
              <span className={styles.code}>{line.code}</span>
              <span className={styles.destination}>{destinationOf(line, direction)}</span>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
