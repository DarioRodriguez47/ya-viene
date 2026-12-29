import { StyleSheet, Text, View } from "react-native";
import { color, font, size, space } from "../shared/tokens";

export default function Home() {
  return (
    <View style={styles.screen}>
      <Text style={styles.text}>Todavía no guardas paradas.</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { padding: space[4] },
  text: { color: color.asfalto, fontFamily: font.texto, fontSize: size.l },
});
