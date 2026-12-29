import { SofiaSans_400Regular } from "@expo-google-fonts/sofia-sans/400Regular";
import { SofiaSans_600SemiBold } from "@expo-google-fonts/sofia-sans/600SemiBold";
import { SofiaSansExtraCondensed_800ExtraBold } from "@expo-google-fonts/sofia-sans-extra-condensed/800ExtraBold";
import { useFonts } from "expo-font";
import { Stack } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { color, font, size } from "../shared/tokens";

export default function RootLayout() {
  const [loaded, failed] = useFonts({
    SofiaSans_400Regular,
    SofiaSans_600SemiBold,
    SofiaSansExtraCondensed_800ExtraBold,
  });
  // A font that fails to load falls back to the system one; waiting for it would be worse.
  if (!loaded && !failed) return null;

  return (
    <>
      <StatusBar style="dark" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: color.nube },
          headerTintColor: color.asfalto,
          headerTitleStyle: { fontFamily: font.letrero, fontSize: size.xl },
          headerShadowVisible: false,
          contentStyle: { backgroundColor: color.cielo },
        }}
      >
        <Stack.Screen name="index" options={{ title: "Ya viene" }} />
      </Stack>
    </>
  );
}
