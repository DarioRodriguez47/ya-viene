import type { LineSummary } from "@yaviene/client";
import { Pressable, StyleSheet, Text, View } from "react-native";
import { useCached } from "../../shared/hooks";
import { useServices } from "../../shared/services";
import { color, font, size, space, systemColor, TOUCH_TARGET } from "../../shared/tokens";
import { ActionButton } from "../../shared/ui/ActionButton";
import { Notice } from "../../shared/ui/Notice";

/** The lines as windshield signs; also the way in when there is no location. */
export function LineList({ onOpenLine }: { onOpenLine(lineId: string): void }) {
  const { catalog } = useServices();
  const lines = useCached("lines", () => catalog.lines());

  if (lines.value) {
    return (
      <View style={styles.list}>
        {lines.value.map((line) => (
          <LineSign key={line.id} line={line} onPress={() => onOpenLine(line.id)} />
        ))}
      </View>
    );
  }
  if (!lines.failed) return <Notice title="Cargando las líneas" />;
  return (
    <View style={styles.list}>
      <Notice title="Sin conexión.">Todavía no tenemos la lista de líneas.</Notice>
      <ActionButton label="Reintentar" onPress={lines.retry} />
    </View>
  );
}

function LineSign({ line, onPress }: { readonly line: LineSummary; onPress(): void }) {
  const terminals = `${line.southTerminal} a ${line.northTerminal}`;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Línea ${line.code}, ${terminals}`}
      onPress={onPress}
      style={[styles.sign, { backgroundColor: systemColor[line.system] }]}
    >
      <Text style={styles.code} maxFontSizeMultiplier={1.6}>
        {line.code}
      </Text>
      <Text style={styles.terminals}>{terminals}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  list: { gap: space[3] },
  sign: {
    minHeight: TOUCH_TARGET,
    flexDirection: "row",
    flexWrap: "wrap",
    alignItems: "center",
    columnGap: space[4],
    paddingHorizontal: space[4],
    paddingVertical: space[2],
  },
  code: { minWidth: 56, color: color.nube, fontFamily: font.letrero, fontSize: size["3xl"] },
  terminals: { flex: 1, color: color.nube, fontFamily: font.letrero, fontSize: size.xl },
});
