import type { Direction, Line } from "@yaviene/client";
import { useState } from "react";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useCached } from "../../shared/hooks";
import { destinationOf, DIRECTION_WORD } from "../../shared/labels";
import { useServices } from "../../shared/services";
import { color, font, size, space, systemColor, TOUCH_TARGET } from "../../shared/tokens";
import { ActionButton } from "../../shared/ui/ActionButton";
import { Notice } from "../../shared/ui/Notice";
import { Screen } from "../../shared/ui/Screen";
import { Sign } from "../../shared/ui/Sign";

const DIRECTIONS: readonly Direction[] = ["northbound", "southbound"];

/** Stops come ordered by progress; the thread is always read with north at the top. */
const NORTH_FIRST: Record<Direction, <T>(stops: readonly T[]) => readonly T[]> = {
  northbound: (stops) => [...stops].reverse(),
  southbound: (stops) => stops,
};

interface LineScreenProps {
  readonly lineId: string;
  onOpenStop(stopId: string): void;
}

export function LineScreen({ lineId, onOpenStop }: LineScreenProps) {
  const { catalog } = useServices();
  const line = useCached(`line:${lineId}`, () => catalog.line(lineId));

  if (line.value) {
    return (
      <Screen>
        <Stops line={line.value} onOpenStop={onOpenStop} />
      </Screen>
    );
  }
  return (
    <Screen>
      {!line.failed && <Notice title="Cargando la línea" />}
      {line.failed && (
        <>
          <Notice title="Sin conexión.">Todavía no tenemos los datos de esta línea.</Notice>
          <ActionButton label="Reintentar" onPress={line.retry} />
        </>
      )}
    </Screen>
  );
}

function Stops({ line, onOpenStop }: { readonly line: Line; onOpenStop(stopId: string): void }) {
  const [direction, setDirection] = useState<Direction>("northbound");
  const stops = line.directions.find((candidate) => candidate.direction === direction)?.stops ?? [];
  const tint = systemColor[line.system];

  return (
    <>
      <Sign code={line.code} destination={destinationOf(line, direction)} system={line.system} />
      <View style={styles.directions}>
        {DIRECTIONS.map((option) => (
          <View key={option} style={styles.direction}>
            <ActionButton
              label={`Voy al ${DIRECTION_WORD[option]}`}
              selected={option === direction}
              onPress={() => setDirection(option)}
            />
          </View>
        ))}
      </View>
      <View style={styles.thread}>
        {NORTH_FIRST[direction](stops).map((stop) => (
          <Pressable
            key={stop.id}
            accessibilityRole="button"
            accessibilityLabel={stop.name}
            onPress={() => onOpenStop(stop.id)}
            style={styles.stop}
          >
            <View style={[styles.rail, { backgroundColor: tint }]} />
            <View style={[styles.dot, { borderColor: tint }]} />
            <Text style={styles.name}>{stop.name}</Text>
          </Pressable>
        ))}
      </View>
    </>
  );
}

const styles = StyleSheet.create({
  directions: { flexDirection: "row", flexWrap: "wrap", gap: space[2] },
  direction: { flexGrow: 1 },
  thread: { backgroundColor: color.nube },
  stop: {
    minHeight: TOUCH_TARGET,
    flexDirection: "row",
    alignItems: "center",
    paddingRight: space[4],
  },
  rail: { position: "absolute", top: 0, bottom: 0, left: space[5] - 3, width: 6 },
  dot: {
    width: 16,
    height: 16,
    marginLeft: space[5] - 8,
    marginRight: space[4],
    borderWidth: 4,
    borderRadius: 8,
    backgroundColor: color.nube,
  },
  name: {
    flex: 1,
    paddingVertical: space[2],
    color: color.asfalto,
    fontFamily: font.texto,
    fontSize: size.l,
  },
});
