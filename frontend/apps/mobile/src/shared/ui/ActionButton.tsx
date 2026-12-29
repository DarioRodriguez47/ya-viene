import { Pressable, StyleSheet, Text } from "react-native";
import { color, font, size, space, TOUCH_TARGET } from "../tokens";

interface ActionButtonProps {
  readonly label: string;
  onPress(): void;
  /** The dark version marks what is already chosen. */
  readonly selected?: boolean;
}

export function ActionButton({ label, onPress, selected = false }: ActionButtonProps) {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityState={{ selected }}
      onPress={onPress}
      style={[styles.button, selected && styles.selected]}
    >
      <Text style={[styles.label, selected && styles.selectedLabel]}>{label}</Text>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  button: {
    minHeight: TOUCH_TARGET,
    justifyContent: "center",
    alignItems: "center",
    paddingHorizontal: space[4],
    paddingVertical: space[2],
    borderWidth: 2,
    borderColor: color.asfalto,
    backgroundColor: color.nube,
  },
  selected: { backgroundColor: color.asfalto },
  label: { color: color.asfalto, fontFamily: font.fuerte, fontSize: size.m, textAlign: "center" },
  selectedLabel: { color: color.nube },
});
