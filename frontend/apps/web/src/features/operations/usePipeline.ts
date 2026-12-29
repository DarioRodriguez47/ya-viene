import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { useServices } from "../../shared/services";
import { observe, startMeasuring, type Recovery } from "./recovery";

const REFRESH_MS = 1_000;
const MEASURING_REFRESH_MS = 500;

/** The health of the pipeline, polled, and the measurement of the last provoked crash. */
export function usePipeline() {
  const { operations } = useServices();
  const [recovery, setRecovery] = useState<Recovery | null>(null);

  const pipeline = useQuery({
    queryKey: ["pipeline"],
    queryFn: async () => {
      const data = await operations.getPipeline();
      const at = Date.now();
      setRecovery((current) => observe(current, data.partitions, at));
      return data;
    },
    retry: false,
    staleTime: 0,
    refetchInterval: recovery?.phase === "measuring" ? MEASURING_REFRESH_MS : REFRESH_MS,
  });

  return {
    pipeline,
    recovery,
    startMeasurement: () => {
      if (pipeline.data) setRecovery(startMeasuring(pipeline.data.partitions, Date.now()));
    },
    cancelMeasurement: () => setRecovery(null),
  };
}
