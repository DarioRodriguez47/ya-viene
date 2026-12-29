import { useSyncExternalStore } from "react";
import { StyleSheet, Text } from "react-native";
import type { SavedStop } from "../../shared/savedStops";
import { useServices } from "../../shared/services";
import { color, font, size } from "../../shared/tokens";
import { ActionButton } from "../../shared/ui/ActionButton";
import { Screen } from "../../shared/ui/Screen";
import { SavedRow } from "./SavedRow";

interface SavedScreenProps {
  readonly visible: boolean;
  onOpenStop(stop: SavedStop): void;
  onNearby(): void;
  onLines(): void;
}

export function SavedScreen({ visible, onOpenStop, onNearby, onLines }: SavedScreenProps) {
  const { saved } = useServices();
  const stops = useSyncExternalStore(saved.subscribe, saved.getSnapshot);

  return (
    <Screen>
      <Text style={styles.title} accessibilityRole="header">
        Mis paradas
      </Text>
      {stops?.length === 0 && <Text style={styles.empty}>Todavía no guardas paradas.</Text>}
      {stops?.map((stop) => (
        <SavedRow key={stop.stopId} stop={stop} visible={visible} onPress={() => onOpenStop(stop)} />
      ))}
      <ActionButton label="Paradas cercanas" onPress={onNearby} />
      <ActionButton label="Elegir por línea" onPress={onLines} />
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { color: color.asfalto, fontFamily: font.letrero, fontSize: size["2xl"] },
  empty: { color: color.asfalto, fontFamily: font.texto, fontSize: size.l },
});
