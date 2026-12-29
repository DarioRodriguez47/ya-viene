import { arrivalsForStop, formatRange, speakRange } from "@yaviene/client";
import { Pressable, StyleSheet, Text, View } from "react-native";
import type { FeedState } from "../../shared/feeds";
import { useLineFeed, useNow } from "../../shared/hooks";
import type { SavedStop } from "../../shared/savedStops";
import { formatClock } from "../../shared/time";
import { color, font, size, space, systemColor, TOUCH_TARGET } from "../../shared/tokens";

function staleness({ connection, updatedAt, clockOffsetMs }: FeedState): string | null {
  if (connection === "live" || updatedAt === null) return null;
  const at = `Datos de las ${formatClock(updatedAt + clockOffsetMs)}`;
  return connection === "reconnecting" ? `Sin conexión. ${at}` : at;
}

/** Why there is no range to show. */
function nothingComing({ connection, updatedAt }: FeedState): string {
  if (updatedAt === null) return "Sin datos de buses";
  return connection === "live" ? "Ningún bus en camino" : "Sin llegadas vigentes";
}

interface SavedRowProps {
  readonly stop: SavedStop;
  readonly visible: boolean;
  onPress(): void;
}

export function SavedRow({ stop, visible, onPress }: SavedRowProps) {
  const feed = useLineFeed(stop.lineId, visible);
  const now = useNow();
  const [next] = arrivalsForStop(feed.data, stop.stopId, now + feed.clockOffsetMs);
  const range = next ? formatRange(next) : nothingComing(feed);
  const spoken = next ? `próximo bus ${speakRange(next)}` : range.toLowerCase();
  const note = staleness(feed);
  const label = [
    `${stop.name}, línea ${stop.lineCode} hacia ${stop.destination}`,
    spoken,
    note,
  ].filter(Boolean);

  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label.join(", ")}
      onPress={onPress}
      style={[styles.row, { borderLeftColor: systemColor[stop.system] }]}
    >
      <View style={styles.heading}>
        <Text style={[styles.code, { color: systemColor[stop.system] }]}>{stop.lineCode}</Text>
        <Text style={styles.name}>{stop.name}</Text>
      </View>
      <Text style={styles.destination}>{`Hacia ${stop.destination}`}</Text>
      <Text style={next ? styles.range : styles.destination} maxFontSizeMultiplier={1.6}>
        {range}
      </Text>
      {note && <Text style={styles.note}>{note}</Text>}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: {
    minHeight: TOUCH_TARGET,
    paddingHorizontal: space[4],
    paddingVertical: space[3],
    borderLeftWidth: 8,
    backgroundColor: color.nube,
  },
  heading: { flexDirection: "row", flexWrap: "wrap", alignItems: "baseline", columnGap: space[3] },
  code: { fontFamily: font.letrero, fontSize: size.xl },
  name: { flexShrink: 1, color: color.asfalto, fontFamily: font.letrero, fontSize: size.xl },
  destination: { color: color.asfaltoSuave, fontFamily: font.texto, fontSize: size.m },
  range: { color: color.asfalto, fontFamily: font.letrero, fontSize: size["2xl"] },
  note: { color: color.asfalto, fontFamily: font.fuerte, fontSize: size.s },
});
