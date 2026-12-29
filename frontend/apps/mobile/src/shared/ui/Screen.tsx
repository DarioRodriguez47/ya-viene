import type { ReactNode } from "react";
import { ScrollView, StyleSheet, Text } from "react-native";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { color, font, size, space } from "../tokens";

export const DISCLAIMER =
  "Buses simulados sobre rutas reales de Quito. Datos © OpenStreetMap contributors";

/** Every screen scrolls, so large text never pushes anything out of reach, and ends the same way. */
export function Screen({ children }: { readonly children: ReactNode }) {
  const { bottom } = useSafeAreaInsets();
  return (
    <ScrollView contentContainerStyle={[styles.content, { paddingBottom: space[5] + bottom }]}>
      {children}
      <Text style={styles.disclaimer}>{DISCLAIMER}</Text>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  content: {
    flexGrow: 1,
    gap: space[4],
    padding: space[4],
    width: "100%",
    maxWidth: 640,
    alignSelf: "center",
  },
  disclaimer: {
    marginTop: "auto",
    paddingTop: space[4],
    color: color.asfaltoSuave,
    fontFamily: font.texto,
    fontSize: size.s,
  },
});
