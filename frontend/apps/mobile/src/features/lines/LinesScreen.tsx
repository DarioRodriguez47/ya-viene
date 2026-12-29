import { Screen } from "../../shared/ui/Screen";
import { LineList } from "./LineList";

export function LinesScreen({ onOpenLine }: { onOpenLine(lineId: string): void }) {
  return (
    <Screen>
      <LineList onOpenLine={onOpenLine} />
    </Screen>
  );
}
