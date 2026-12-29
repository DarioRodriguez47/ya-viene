import * as Location from "expo-location";
import type { Locator } from "./locator";

export const expoLocator: Locator = {
  async locate() {
    try {
      const { granted } = await Location.requestForegroundPermissionsAsync();
      if (!granted) return { kind: "denied" };
      const { coords } = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      return { kind: "granted", latitude: coords.latitude, longitude: coords.longitude };
    } catch {
      return { kind: "unavailable" };
    }
  },
};
