import type { LineSummary, NearbyStop } from "@yaviene/client";
import { useCallback, useEffect, useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useCached } from "../../shared/hooks";
import { destinationOf } from "../../shared/labels";
import { useServices } from "../../shared/services";
import { color, font, size, space, systemColor, TOUCH_TARGET } from "../../shared/tokens";
import { ActionButton } from "../../shared/ui/ActionButton";
import { Notice } from "../../shared/ui/Notice";
import { Screen } from "../../shared/ui/Screen";
import { LineList } from "../lines/LineList";

type Search =
  | { readonly kind: "searching" | "denied" | "unavailable" | "unreachable" }
  | { readonly kind: "found"; readonly stops: readonly NearbyStop[] };

const PROBLEMS = {
  denied: "No tenemos permiso para ver tu ubicación.",
  unavailable: "No pudimos encontrar tu ubicación.",
  unreachable: "Sin conexión. No podemos buscar paradas cercanas.",
} as const;

interface NearbyScreenProps {
  onOpenStop(lineId: string, stopId: string): void;
  onOpenLine(lineId: string): void;
}

export function NearbyScreen({ onOpenStop, onOpenLine }: NearbyScreenProps) {
  const { search, retry } = useNearbyStops();

  return (
    <Screen>
      <Results search={search} onOpenStop={onOpenStop} onOpenLine={onOpenLine} />
      {(search.kind === "unavailable" || search.kind === "unreachable") && (
        <ActionButton label="Reintentar" onPress={retry} />
      )}
    </Screen>
  );
}

function useNearbyStops() {
  const { locator, network } = useServices();
  const [search, setSearch] = useState<Search>({ kind: "searching" });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let cancelled = false;
    const find = async (): Promise<Search> => {
      const fix = await locator.locate();
      if (fix.kind !== "granted") return fix;
      try {
        const stops = await network.findNearbyStops(fix.latitude, fix.longitude);
        return { kind: "found", stops };
      } catch {
        return { kind: "unreachable" };
      }
    };
    void find().then((result) => {
      if (!cancelled) setSearch(result);
    });
    return () => {
      cancelled = true;
    };
  }, [locator, network, attempt]);

  const retry = useCallback(() => {
    setSearch({ kind: "searching" });
    setAttempt((previous) => previous + 1);
  }, []);

  return { search, retry };
}

type ResultsProps = NearbyScreenProps & { readonly search: Search };

function Results({ search, onOpenStop, onOpenLine }: ResultsProps) {
  if (search.kind === "searching") return <Notice title="Buscando paradas cerca de ti" />;
  if (search.kind === "found" && search.stops.length > 0) {
    return <StopList stops={search.stops} onOpenStop={onOpenStop} />;
  }
  const title =
    search.kind === "found" ? "No hay paradas a menos de 1 km." : PROBLEMS[search.kind];
  return (
    <>
      <Notice title={title}>Elige tu parada por línea.</Notice>
      <LineList onOpenLine={onOpenLine} />
    </>
  );
}

interface StopListProps {
  readonly stops: readonly NearbyStop[];
  onOpenStop(lineId: string, stopId: string): void;
}

function StopList({ stops, onOpenStop }: StopListProps) {
  const { catalog } = useServices();
  const lines = useCached("lines", () => catalog.lines());

  return (
    <View style={styles.list}>
      {stops.map((near) => (
        <NearbyRow
          key={near.stop.id}
          near={near}
          line={lines.value?.find((line) => line.id === near.lineId)}
          onPress={() => onOpenStop(near.lineId, near.stop.id)}
        />
      ))}
    </View>
  );
}

interface NearbyRowProps {
  readonly near: NearbyStop;
  readonly line: LineSummary | undefined;
  onPress(): void;
}

function NearbyRow({ near, line, onPress }: NearbyRowProps) {
  const meters = Math.round(near.distanceMeters);
  const way = line ? `Línea ${line.code} hacia ${destinationOf(line, near.direction)}` : "";
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={[near.stop.name, way, `a ${meters} metros`].filter(Boolean).join(", ")}
      onPress={onPress}
      style={[styles.row, line && { borderLeftColor: systemColor[line.system] }]}
    >
      <View style={styles.text}>
        <Text style={styles.name}>{near.stop.name}</Text>
        {way !== "" && <Text style={styles.way}>{way}</Text>}
      </View>
      <Text style={styles.distance}>{`${meters} m`}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[2] },
  row: {
    minHeight: TOUCH_TARGET,
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    columnGap: space[3],
    paddingHorizontal: space[4],
    paddingVertical: space[2],
    borderLeftWidth: 8,
    borderLeftColor: color.lineaGris,
    backgroundColor: color.nube,
  },
  text: { flex: 1, minWidth: 180 },
  name: { color: color.asfalto, fontFamily: font.letrero, fontSize: size.xl },
  way: { color: color.asfaltoSuave, fontFamily: font.texto, fontSize: size.m },
  distance: { color: color.asfalto, fontFamily: font.fuerte, fontSize: size.l },
});
