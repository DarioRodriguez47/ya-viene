import type { ArrivalsApi, LineStream, NetworkApi, OperationsApi } from "@yaviene/client";
import { createContext, useContext } from "react";

/** Everything that reaches outside the page. Built once in main.tsx, faked in tests. */
export interface Services {
  readonly network: Pick<NetworkApi, "listLines" | "getLine">;
  readonly arrivals: Pick<ArrivalsApi, "getAccuracy">;
  readonly operations: Pick<OperationsApi, "getPipeline" | "crashTrackingWorker">;
  createLineStream(lineId: string): LineStream;
}

const ServicesContext = createContext<Services | null>(null);

export const ServicesProvider = ServicesContext.Provider;

export function useServices(): Services {
  const services = useContext(ServicesContext);
  if (!services) throw new Error("ServicesProvider is missing");
  return services;
}
