import type { LineSummary } from "@yaviene/client";
import { StyleSheet, Text, View } from "react-native";
import { color, font, size, space, systemColor } from "../tokens";

interface SignProps {
  readonly code: string;
  readonly destination: string;
  readonly system: LineSummary["system"];
}

/** A windshield sign: condensed letters on one flat colour, showing where the bus is going. */
export function Sign({ code, destination, system }: SignProps) {
  return (
    <View
      accessible
      accessibilityLabel={`Línea ${code} hacia ${destination}`}
      style={[styles.sign, { backgroundColor: systemColor[system] }]}
    >
      <Text style={styles.code} maxFontSizeMultiplier={1.6}>
        {code}
      </Text>
      <Text style={styles.destination}>{destination}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  sign: {
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "baseline",
    columnGap: space[3],
    paddingHorizontal: space[4],
    paddingVertical: space[2],
  },
  code: { color: color.nube, fontFamily: font.letrero, fontSize: size["2xl"] },
  destination: { flexShrink: 1, color: color.nube, fontFamily: font.letrero, fontSize: size.xl },
});
