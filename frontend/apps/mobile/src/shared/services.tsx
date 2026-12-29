import { createContext, useContext } from "react";
import type { Catalog } from "./catalog";
import type { LineFeeds } from "./feeds";
import type { SavedStops } from "./savedStops";

/** Everything that reaches outside the screen. Built once in the root layout, faked in tests. */
export interface Services {
  readonly catalog: Catalog;
  readonly saved: SavedStops;
  readonly feeds: LineFeeds;
  now(): number;
}

const ServicesContext = createContext<Services | null>(null);

export const ServicesProvider = ServicesContext.Provider;

export function useServices(): Services {
  const services = useContext(ServicesContext);
  if (!services) throw new Error("ServicesProvider is missing");
  return services;
}
