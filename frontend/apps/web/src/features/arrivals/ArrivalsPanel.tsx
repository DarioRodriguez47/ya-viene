import {
  arrivalsForStop,
  speakRange,
  type Direction,
  type LineStreamState,
  type Stop,
  type StopArrival,
} from "@yaviene/client";
import { DIRECTION_WORD, OPPOSITE } from "../../shared/labels";
import { Notice } from "../../shared/Notice";
import type { Candidate } from "./announcement";
import { Announcer } from "./Announcer";
import { ArrivalList } from "./ArrivalList";
import styles from "./ArrivalsPanel.module.css";
import { ConnectionNotice } from "./ConnectionNotice";

const SHOWN = 3;

interface ArrivalsPanelProps {
  readonly system: "trolebus" | "ecovia";
  readonly direction: Direction;
  /** North first, as in the thread. */
  readonly stops: readonly Stop[];
  readonly selectedId: string | null;
  readonly live: LineStreamState;
  /** Device time. */
  readonly now: number;
  onSelect(stopId: string): void;
  onSwitchDirection(direction: Direction): void;
}

export function ArrivalsPanel(props: ArrivalsPanelProps) {
  const { system, direction, stops, selectedId, live, now, onSelect, onSwitchDirection } = props;
  const serverNow = now + live.clockOffsetMs;
  const stop = stops.find((candidate) => candidate.id === selectedId);
  const loaded = live.updatedAt !== null;
  const arrivals = stop ? arrivalsForStop(live.data, stop.id, serverNow).slice(0, SHOWN) : [];

  return (
    <section className={styles.panel} data-system={system} aria-label="Llegadas">
      <ConnectionNotice live={live} now={now} />
      <label className={styles.picker}>
        <span>Tu parada</span>
        <select value={stop?.id ?? ""} onChange={(event) => onSelect(event.target.value)}>
          <option value="" disabled>
            Elige una parada
          </option>
          {stops.map(({ id, name }) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <Body
        stop={stop}
        loaded={loaded}
        arrivals={arrivals}
        now={serverNow}
        otherWay={{
          label: `Ver hacia el ${DIRECTION_WORD[OPPOSITE[direction]]}`,
          onClick: () => onSwitchDirection(OPPOSITE[direction]),
        }}
      />
      <Announcer candidate={stop && loaded ? announce(stop, arrivals) : null} now={now} />
    </section>
  );
}

function announce(stop: Stop, [next]: readonly StopArrival[]): Candidate {
  if (!next) return { key: `${stop.id}|none`, text: `${stop.name}: ningún bus en camino.` };
  return {
    key: `${stop.id}|${next.arriving ? "arriving" : "coming"}`,
    text: `${stop.name}: próximo bus ${speakRange(next)}.`,
  };
}

interface BodyProps {
  readonly stop: Stop | undefined;
  readonly loaded: boolean;
  readonly arrivals: readonly StopArrival[];
  readonly now: number;
  readonly otherWay: { readonly label: string; onClick(): void };
}

function Body({ stop, loaded, arrivals, now, otherWay }: BodyProps) {
  if (!stop) {
    return <p className={styles.hint}>Elige tu parada aquí o tócala en el recorrido.</p>;
  }
  if (!loaded) return <p className={styles.hint}>Buscando buses</p>;
  if (!arrivals.length) {
    return (
      <Notice title="Ningún bus viene hacia esta parada." action={otherWay}>
        Espera unos minutos o revisa el otro sentido.
      </Notice>
    );
  }
  return <ArrivalList arrivals={arrivals} now={now} />;
}
