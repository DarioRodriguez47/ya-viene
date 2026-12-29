import { arrivalsForStop } from "@yaviene/client";
import { useSyncExternalStore } from "react";
import { StyleSheet, Text } from "react-native";
import { useCached, useLineFeed, useNow } from "../../shared/hooks";
import { stopOf, type SavedStop } from "../../shared/savedStops";
import { useServices } from "../../shared/services";
import { color, font, size, systemColor } from "../../shared/tokens";
import { ActionButton } from "../../shared/ui/ActionButton";
import { Notice } from "../../shared/ui/Notice";
import { Screen } from "../../shared/ui/Screen";
import { Sign } from "../../shared/ui/Sign";
import { ArrivalList } from "./ArrivalList";
import { Freshness } from "./Freshness";

const SHOWN = 3;

interface StopScreenProps {
  readonly lineId: string;
  readonly stopId: string;
  readonly visible: boolean;
}

export function StopScreen({ lineId, stopId, visible }: StopScreenProps) {
  const { catalog, saved } = useServices();
  const line = useCached(`line:${lineId}`, () => catalog.line(lineId));
  const savedStops = useSyncExternalStore(saved.subscribe, saved.getSnapshot);
  const remembered = savedStops?.find((candidate) => candidate.stopId === stopId);
  const stop = (line.value && stopOf(line.value, stopId)) ?? remembered;

  if (!stop) {
    return (
      <Screen>
        <Missing loaded={line.value !== null} failed={line.failed} onRetry={line.retry} />
      </Screen>
    );
  }
  return (
    <Screen>
      <Sign code={stop.lineCode} destination={stop.destination} system={stop.system} />
      <Text style={styles.name} accessibilityRole="header">
        {stop.name}
      </Text>
      <Arrivals stop={stop} visible={visible} />
      <ActionButton
        label={remembered ? "Quitar de mis paradas" : "Guardar parada"}
        selected={remembered !== undefined}
        onPress={() => void saved.toggle(stop)}
      />
    </Screen>
  );
}

function Arrivals({ stop, visible }: { readonly stop: SavedStop; readonly visible: boolean }) {
  const feed = useLineFeed(stop.lineId, visible);
  const now = useNow();
  const serverNow = now + feed.clockOffsetMs;
  const arrivals = arrivalsForStop(feed.data, stop.stopId, serverNow).slice(0, SHOWN);

  return (
    <>
      <Freshness feed={feed} now={now} />
      {arrivals.length > 0 && (
        <ArrivalList arrivals={arrivals} now={serverNow} tint={systemColor[stop.system]} />
      )}
      {arrivals.length === 0 && feed.updatedAt !== null && (
        <Notice
          title={
            feed.connection === "live"
              ? "Ningún bus viene hacia esta parada."
              : "No quedan llegadas vigentes en los datos guardados."
          }
        />
      )}
    </>
  );
}

interface MissingProps {
  readonly loaded: boolean;
  readonly failed: boolean;
  onRetry(): void;
}

function Missing({ loaded, failed, onRetry }: MissingProps) {
  if (loaded) return <Notice title="Esta parada ya no existe." />;
  if (!failed) return <Notice title="Cargando la parada" />;
  return (
    <>
      <Notice title="Sin conexión.">Todavía no tenemos los datos de esta línea.</Notice>
      <ActionButton label="Reintentar" onPress={onRetry} />
    </>
  );
}

const styles = StyleSheet.create({
  name: { color: color.asfalto, fontFamily: font.letrero, fontSize: size["2xl"] },
});
