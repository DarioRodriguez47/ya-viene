import { useQuery } from "@tanstack/react-query";
import type { Line, LineSummary } from "@yaviene/client";
import { useNavigate, useParams, useSearchParams } from "react-router";
import { ArrivalsPanel } from "../features/arrivals/ArrivalsPanel";
import { DirectionSwitch } from "../features/line/DirectionSwitch";
import { LineOverview } from "../features/line/LineOverview";
import { LineSigns } from "../features/line/LineSigns";
import { RouteMap } from "../features/line/RouteMap";
import { Thread } from "../features/line/Thread";
import { hasBusBefore, locateBuses, northFirst } from "../features/line/threadLayout";
import { DIRECTION_WORD } from "../shared/labels";
import { Notice } from "../shared/Notice";
import { useServices } from "../shared/services";
import { useLineStream } from "../shared/useLineStream";
import { useNow } from "../shared/useNow";
import { useTitle } from "../shared/useTitle";
import styles from "./LinePage.module.css";
import { readSelection, twinStop, writeSelection, type Selection } from "./selection";

export function LinePage() {
  return (
    <main className={styles.page}>
      <LineContent />
    </main>
  );
}

function LineContent() {
  const { network } = useServices();
  const { lineId } = useParams();
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const lines = useQuery({ queryKey: ["lines"], queryFn: () => network.listLines() });

  if (lines.isPending) {
    return (
      <p className={styles.message} role="status">
        Cargando las líneas
      </p>
    );
  }
  if (lines.isError) {
    return (
      <div className={styles.message}>
        <Notice
          title="No pudimos cargar las líneas."
          action={{ label: "Reintentar", onClick: () => void lines.refetch() }}
        >
          El servidor no responde. Seguimos intentando cada pocos segundos.
        </Notice>
      </div>
    );
  }

  const selected = lines.data.find((line) => line.id === (lineId ?? lines.data[0]?.id));
  if (!selected) {
    return (
      <div className={styles.message}>
        <Notice
          title="No encontramos esa línea."
          action={{ label: "Ver las líneas disponibles", onClick: () => void navigate("/") }}
        />
      </div>
    );
  }

  return (
    <LineView
      key={selected.id}
      lines={lines.data}
      summary={selected}
      selection={readSelection(params)}
    />
  );
}

interface LineViewProps {
  readonly lines: readonly LineSummary[];
  readonly summary: LineSummary;
  readonly selection: Selection;
}

function LineView({ lines, summary, selection }: LineViewProps) {
  const { network } = useServices();
  const [, setParams] = useSearchParams();
  const detail = useQuery({ queryKey: ["line", summary.id], queryFn: () => network.getLine(summary.id) });
  const { direction } = selection;
  const select = (next: Selection) => setParams(writeSelection(next), { replace: true });
  const changeDirection = (next: Selection["direction"]) =>
    select({ direction: next, stopId: detail.data ? twinOf(detail.data, selection, next) : null });
  const hrefOf = (lineId: string) => `/linea/${lineId}?${writeSelection({ direction, stopId: null })}`;
  const stop =
    detail.data && routeOf(detail.data, direction)?.stops.find(({ id }) => id === selection.stopId);
  useTitle(stop ? `${summary.code} · ${stop.name}` : `${summary.code} hacia el ${DIRECTION_WORD[direction]}`);

  return (
    <>
      <h1 className="sr-only">
        Línea {summary.code} hacia el {DIRECTION_WORD[direction]}
      </h1>
      <div className={styles.toolbar}>
        <LineSigns lines={lines} selectedId={summary.id} direction={direction} hrefOf={hrefOf} />
        <DirectionSwitch value={direction} onChange={changeDirection} />
      </div>
      {detail.isError && (
        <div className={styles.message}>
          <Notice
            title="No pudimos cargar el recorrido."
            action={{ label: "Reintentar", onClick: () => void detail.refetch() }}
          />
        </div>
      )}
      {detail.data && (
        <LiveLine
          line={detail.data}
          selection={selection}
          onSelectStop={(next) => select({ direction, stopId: next })}
          onSwitchDirection={changeDirection}
        />
      )}
    </>
  );
}

const routeOf = (line: Line, direction: Selection["direction"]) =>
  line.directions.find((route) => route.direction === direction);

function twinOf(line: Line, from: Selection, to: Selection["direction"]) {
  return twinStop(from.stopId, routeOf(line, from.direction)?.stops ?? [], routeOf(line, to)?.stops ?? []);
}

interface LiveLineProps {
  readonly line: Line;
  readonly selection: Selection;
  onSelectStop(stopId: string): void;
  onSwitchDirection(direction: Selection["direction"]): void;
}

function LiveLine({ line, selection, onSelectStop, onSwitchDirection }: LiveLineProps) {
  const live = useLineStream(line.id);
  const now = useNow();
  const route = routeOf(line, selection.direction);
  if (!route) return null;
  const stop = route.stops.find((candidate) => candidate.id === selection.stopId);

  return (
    <div className={styles.board}>
      <div className={styles.arrivals}>
        <ArrivalsPanel
          system={line.system}
          overview={(staleSince) => (
            <LineOverview
              code={line.code}
              direction={route.direction}
              buses={locateBuses(live.data.vehicles, route.direction, route.stops)}
              staleSince={staleSince}
            />
          )}
          busBeforeStop={stop !== undefined && hasBusBefore(live.data.vehicles, route.direction, stop)}
          direction={route.direction}
          stops={northFirst(route.direction, route.stops)}
          selectedId={stop?.id ?? null}
          live={live}
          now={now}
          onSelect={onSelectStop}
          onSwitchDirection={onSwitchDirection}
        />
      </div>
      <div className={styles.thread}>
        <Thread
          line={line}
          direction={route.direction}
          stops={route.stops}
          vehicles={live.data.vehicles}
          selectedId={stop?.id ?? null}
          onSelect={onSelectStop}
        />
      </div>
      <div className={styles.map}>
        <RouteMap line={line} route={route} vehicles={live.data.vehicles} selectedId={stop?.id ?? null} />
      </div>
    </div>
  );
}
