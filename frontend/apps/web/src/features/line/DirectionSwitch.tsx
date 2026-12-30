import type { Direction } from "@yaviene/client";
import { Arrow } from "../../shared/Arrow";
import { DIRECTION_WORD } from "../../shared/labels";
import styles from "./DirectionSwitch.module.css";

const DIRECTIONS: readonly Direction[] = ["northbound", "southbound"];

interface DirectionSwitchProps {
  readonly value: Direction;
  onChange(direction: Direction): void;
}

export function DirectionSwitch({ value, onChange }: DirectionSwitchProps) {
  return (
    <fieldset className={styles.switch}>
      <legend className={styles.legend}>Voy hacia el</legend>
      {DIRECTIONS.map((direction) => (
        <label key={direction} className={styles.option}>
          <input
            type="radio"
            name="direction"
            className={styles.radio}
            checked={direction === value}
            onChange={() => onChange(direction)}
          />
          <span className={styles.word}>
            <Arrow direction={direction === "northbound" ? "up" : "down"} /> {DIRECTION_WORD[direction]}
          </span>
        </label>
      ))}
    </fieldset>
  );
}
