import { StyleSheet, Text, View } from "react-native";
import { color, font, size, space } from "../tokens";

interface NoticeProps {
  readonly title: string;
  readonly children?: string;
}

export function Notice({ title, children }: NoticeProps) {
  return (
    <View style={styles.notice} accessibilityLiveRegion="polite">
      <Text style={styles.title}>{title}</Text>
      {children && <Text style={styles.body}>{children}</Text>}
    </View>
  );
}

const styles = StyleSheet.create({
  notice: {
    gap: space[2],
    paddingHorizontal: space[4],
    paddingVertical: space[3],
    borderLeftWidth: 6,
    borderLeftColor: color.asfalto,
    backgroundColor: color.nube,
  },
  title: { color: color.asfalto, fontFamily: font.fuerte, fontSize: size.m },
  body: { color: color.asfalto, fontFamily: font.texto, fontSize: size.m },
});
