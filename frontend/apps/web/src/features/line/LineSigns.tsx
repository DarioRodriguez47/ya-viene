import type { Direction, LineSummary } from "@yaviene/client";
import { Link } from "react-router";
import { destinationOf } from "../../shared/labels";
import styles from "./LineSigns.module.css";

const SYSTEM_NAME: Record<LineSummary["system"], string> = {
  trolebus: "Trolebús",
  ecovia: "Ecovía",
};

interface LineSignsProps {
  readonly lines: readonly LineSummary[];
  readonly selectedId: string;
  readonly direction: Direction;
  hrefOf(lineId: string): string;
}

/** One sign per line: its code, its system and where its buses are going. */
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
              <span className={styles.code}>{line.code}</span>{" "}
              <span className={styles.text}>
                <span className={styles.system}>{SYSTEM_NAME[line.system]}</span>{" "}
                <span>Hacia {destinationOf(line, direction)}</span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}
