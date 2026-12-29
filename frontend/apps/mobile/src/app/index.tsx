import { useIsFocused, useRouter } from "expo-router";
import { SavedScreen } from "../features/saved/SavedScreen";

export default function Home() {
  const router = useRouter();
  return (
    <SavedScreen
      visible={useIsFocused()}
      onOpenStop={({ lineId, stopId }) =>
        router.push({ pathname: "/stops/[stopId]", params: { stopId, lineId } })
      }
      onNearby={() => router.push("/nearby")}
      onLines={() => router.push("/lines")}
    />
  );
}
