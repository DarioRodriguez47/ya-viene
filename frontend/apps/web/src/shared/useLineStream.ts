import type { LineStreamState } from "@yaviene/client";
import { useEffect, useMemo, useSyncExternalStore } from "react";
import { useServices } from "./services";

export function useLineStream(lineId: string): LineStreamState {
  const { createLineStream } = useServices();
  const stream = useMemo(() => createLineStream(lineId), [createLineStream, lineId]);

  useEffect(() => {
    const interrupt = () => stream.interrupt();
    const restart = () => stream.restart();
    window.addEventListener("offline", interrupt);
    window.addEventListener("online", restart);
    stream.start();
    return () => {
      window.removeEventListener("offline", interrupt);
      window.removeEventListener("online", restart);
      stream.stop();
    };
  }, [stream]);

  return useSyncExternalStore(stream.subscribe, stream.getSnapshot);
}
