import { useLocalSearchParams, useRouter } from "expo-router";
import { LineScreen } from "../../features/lines/LineScreen";

export default function LineRoute() {
  const router = useRouter();
  const { lineId } = useLocalSearchParams<{ lineId: string }>();
  return (
    <LineScreen
      lineId={lineId}
      onOpenStop={(stopId) =>
        router.push({ pathname: "/stops/[stopId]", params: { stopId, lineId } })
      }
    />
  );
}
