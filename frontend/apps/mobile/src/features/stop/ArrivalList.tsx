import { formatRange, speakRange, type StopArrival } from "@yaviene/client";
import { StyleSheet, Text, View } from "react-native";
import { color, font, size, space } from "../../shared/tokens";

const RULER_MS = 30 * 60_000;
const TICKS = ["ahora", "10", "20", "30 min"];

const share = (ms: number) => Math.min(100, Math.max(0, (ms / RULER_MS) * 100));

/** Each arrival is a stretch of the next half hour: the wider the bar, the less certain. */
function RulerBar({ arrival, now, tint }: { arrival: StopArrival; now: number; tint: string }) {
  const left = Math.min(share(arrival.earliestAt - now), 98);
  const width = Math.max(share(arrival.latestAt - now) - left, 2);
  return (
    <View
      style={styles.ruler}
      accessibilityElementsHidden
      importantForAccessibility="no-hide-descendants"
    >
      <View style={styles.axis} />
      {TICKS.map((tick, index) => (
        <View key={tick} style={[styles.tick, { left: `${(index * 100) / 3}%` }]} />
      ))}
      <View style={[styles.bar, { left: `${left}%`, width: `${width}%`, backgroundColor: tint }]} />
    </View>
  );
}

interface ArrivalListProps {
  readonly arrivals: readonly StopArrival[];
  /** Server time. */
  readonly now: number;
  readonly tint: string;
}

export function ArrivalList({ arrivals, now, tint }: ArrivalListProps) {
  return (
    <View>
      {arrivals.map((arrival, index) => (
        <View
          key={arrival.vehicleId}
          accessible
          accessibilityLabel={`${index === 0 ? "Próximo bus" : "Bus siguiente"} ${speakRange(arrival)}`}
          style={[styles.arrival, index === 0 && styles.next]}
        >
          <Text style={[styles.range, index === 0 && styles.nextRange]} maxFontSizeMultiplier={1.6}>
            {formatRange(arrival)}
          </Text>
          <RulerBar arrival={arrival} now={now} tint={tint} />
        </View>
      ))}
      <View
        style={styles.scale}
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
      >
        {TICKS.map((tick) => (
          <Text key={tick} style={styles.tickLabel} maxFontSizeMultiplier={1.4}>
            {tick}
          </Text>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  arrival: { gap: space[2], paddingHorizontal: space[4], paddingVertical: space[3] },
  next: { backgroundColor: color.letrero },
  range: { color: color.asfalto, fontFamily: font.letrero, fontSize: size["2xl"] },
  nextRange: { fontSize: size["3xl"] },
  ruler: { height: 12 },
  axis: { position: "absolute", top: 5, width: "100%", height: 2, backgroundColor: color.asfalto },
  tick: {
    position: "absolute",
    width: 2,
    height: 12,
    marginLeft: -1,
    backgroundColor: color.asfalto,
  },
  bar: { position: "absolute", height: 12 },
  scale: { flexDirection: "row", justifyContent: "space-between", paddingHorizontal: space[4] },
  tickLabel: { color: color.asfaltoSuave, fontFamily: font.texto, fontSize: size.s },
});
