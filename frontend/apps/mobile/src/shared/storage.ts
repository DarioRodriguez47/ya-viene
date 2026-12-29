/** The only thing the app needs from the device to remember something. */
export interface KeyValueStore {
  get(key: string): Promise<string | null>;
  set(key: string, value: string): Promise<void>;
}

/** Null for anything missing, unreadable or of the wrong shape: the app then behaves as new. */
export async function readJson<T>(
  store: KeyValueStore,
  key: string,
  isValid: (value: unknown) => value is T,
): Promise<T | null> {
  try {
    const text = await store.get(key);
    const value: unknown = text === null ? null : JSON.parse(text);
    return isValid(value) ? value : null;
  } catch {
    return null;
  }
}

/** A full disk must not break the screen; the value is simply not remembered. */
export async function writeJson(store: KeyValueStore, key: string, value: unknown): Promise<void> {
  try {
    await store.set(key, JSON.stringify(value));
  } catch (cause) {
    console.warn(`Could not store ${key}`, cause);
  }
}
