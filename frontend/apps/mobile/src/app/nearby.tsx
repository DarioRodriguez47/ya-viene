import { useRouter } from "expo-router";
import { NearbyScreen } from "../features/nearby/NearbyScreen";

export default function Nearby() {
  const router = useRouter();
  return (
    <NearbyScreen
      onOpenStop={(lineId, stopId) =>
        router.push({ pathname: "/stops/[stopId]", params: { stopId, lineId } })
      }
      onOpenLine={(lineId) => router.push({ pathname: "/lines/[lineId]", params: { lineId } })}
    />
  );
}
