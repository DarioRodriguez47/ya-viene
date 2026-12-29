export type Fix =
  | { readonly kind: "granted"; readonly latitude: number; readonly longitude: number }
  | { readonly kind: "denied" }
  /** Allowed, but the phone could not tell where it is. */
  | { readonly kind: "unavailable" };

export interface Locator {
  /** Asks for permission if needed, so it is only called when the passenger wants nearby stops. */
  locate(): Promise<Fix>;
}
