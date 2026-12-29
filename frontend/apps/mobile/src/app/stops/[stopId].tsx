import { useIsFocused, useLocalSearchParams } from "expo-router";
import { StopScreen } from "../../features/stop/StopScreen";

export default function Stop() {
  const { stopId, lineId } = useLocalSearchParams<{ stopId: string; lineId: string }>();
  return <StopScreen stopId={stopId} lineId={lineId} visible={useIsFocused()} />;
}
