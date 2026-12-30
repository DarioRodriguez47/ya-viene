import {
  arrivalsForStop,
  speakRange,
  type Direction,
  type LineStreamState,
  type Stop,
  type StopArrival,
} from "@yaviene/client";
import type { ReactNode } from "react";
import { DIRECTION_WORD, OPPOSITE } from "../../shared/labels";
import { formatClock } from "../../shared/time";
import type { Candidate } from "./announcement";
import { Announcer } from "./Announcer";
import { ArrivalList } from "./ArrivalList";
import styles from "./ArrivalsPanel.module.css";
import { ConnectionNotice } from "./ConnectionNotice";

const SHOWN = 3;
const NO_CHOICE = "Elige una parada";

interface ArrivalsPanelProps {
  readonly system: "trolebus" | "ecovia";
  /** The whole line, shown while no stop is chosen. */
  overview(staleSince: string | null): ReactNode;
  /** A bus has yet to pass the chosen stop. */
  readonly busBeforeStop: boolean;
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
  const { system, overview, busBeforeStop, direction, stops, selectedId } = props;
  const { live, now, onSelect, onSwitchDirection } = props;
  const serverNow = now + live.clockOffsetMs;
  const stop = stops.find((candidate) => candidate.id === selectedId);
  const loaded = live.updatedAt !== null;
  const offline = live.status === "reconnecting";
  const staleSince =
    offline && live.updatedAt !== null ? formatClock(live.updatedAt + live.clockOffsetMs) : null;
  const arrivals = stop ? arrivalsForStop(live.data, stop.id, serverNow).slice(0, SHOWN) : [];

  return (
    <section className={styles.panel} data-system={system} aria-label="Llegadas">
      <ConnectionNotice live={live} now={now} />
      <label className={styles.picker}>
        <span className={styles.prompt}>Tu parada</span>
        {/* A closed select cuts a long name; this wraps it, under the invisible select. */}
        <span className={styles.choice} data-choice={stop?.name ?? NO_CHOICE} aria-hidden="true" />
        <select value={stop?.id ?? ""} onChange={(event) => onSelect(event.target.value)}>
          <option value="" disabled>
            {NO_CHOICE}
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
        offline={offline}
        staleSince={staleSince}
        arrivals={arrivals}
        busBeforeStop={busBeforeStop}
        now={serverNow}
        otherWay={{
          label: `Ver hacia el ${DIRECTION_WORD[OPPOSITE[direction]]}`,
          onClick: () => onSwitchDirection(OPPOSITE[direction]),
        }}
      />
      {!stop && loaded && overview(staleSince)}
      <Announcer candidate={stop && loaded ? announce(stop, arrivals, busBeforeStop) : null} now={now} />
    </section>
  );
}

function announce(stop: Stop, [next]: readonly StopArrival[], busBeforeStop: boolean): Candidate {
  if (!next && busBeforeStop) {
    return { key: `${stop.id}|calculating`, text: `${stop.name}: calculando la llegada.` };
  }
  if (!next) return { key: `${stop.id}|none`, text: `${stop.name}: ningún bus en camino.` };
  return {
    key: `${stop.id}|${next.arriving ? "arriving" : "coming"}`,
    text: `${stop.name}: próximo bus ${speakRange(next)}.`,
  };
}

interface BodyProps {
  readonly stop: Stop | undefined;
  readonly loaded: boolean;
  readonly offline: boolean;
  readonly staleSince: string | null;
  readonly arrivals: readonly StopArrival[];
  readonly busBeforeStop: boolean;
  readonly now: number;
  readonly otherWay: { readonly label: string; onClick(): void };
}

function Body(props: BodyProps) {
  const { stop, loaded, offline, staleSince, arrivals, busBeforeStop, now, otherWay } = props;
  if (!stop) {
    return (
      <Block title="Elige tu parada">
        <p>Elígela en la lista «Tu parada» de arriba o tócala en el recorrido.</p>
      </Block>
    );
  }
  if (!loaded) return <Block title={offline ? "Sin conexión" : "Buscando buses"} />;
  if (!arrivals.length && busBeforeStop) {
    return (
      <Block title="Calculando la llegada">
        <p>Un bus viene hacia esta parada. Todavía no sabemos cuándo llega.</p>
      </Block>
    );
  }
  if (!arrivals.length) {
    return (
      <Block title="Ningún bus en camino" role="status">
        <p>Ningún bus viene hacia esta parada.</p>
        <p>Espera unos minutos o revisa el otro sentido.</p>
        <button type="button" className={styles.action} onClick={otherWay.onClick}>
          {otherWay.label}
        </button>
      </Block>
    );
  }
  return <ArrivalList arrivals={arrivals} now={now} staleSince={staleSince} />;
}

interface BlockProps {
  readonly title: string;
  readonly role?: "status";
  readonly children?: ReactNode;
}

/** Takes the place of the next arrival when there is none to show. */
function Block({ title, role, children }: BlockProps) {
  return (
    <div className={styles.block} role={role}>
      <p className={styles.title}>{title}</p>
      {children}
    </div>
  );
}
