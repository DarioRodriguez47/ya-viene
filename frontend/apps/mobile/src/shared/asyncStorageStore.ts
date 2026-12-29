import AsyncStorage from "@react-native-async-storage/async-storage";
import type { KeyValueStore } from "./storage";

export const asyncStorageStore: KeyValueStore = {
  get: (key) => AsyncStorage.getItem(key),
  set: (key, value) => AsyncStorage.setItem(key, value),
};
