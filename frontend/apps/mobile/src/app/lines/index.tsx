import { useRouter } from "expo-router";
import { LinesScreen } from "../../features/lines/LinesScreen";

export default function Lines() {
  const router = useRouter();
  return (
    <LinesScreen
      onOpenLine={(lineId) => router.push({ pathname: "/lines/[lineId]", params: { lineId } })}
    />
  );
}
