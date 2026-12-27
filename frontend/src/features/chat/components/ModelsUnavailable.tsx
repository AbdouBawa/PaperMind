import { Play } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useStartModels } from "@/features/chat/queries";
import { ApiError } from "@/lib/apiClient";

/** Statt der Modellwahl, solange LM Studio nicht läuft: erklären, was fehlt, und es starten. */
export function ModelsUnavailable({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const start = useStartModels();
  if (!(error instanceof ApiError && error.code === "model_list_unavailable")) {
    return <ErrorState title="Die Modelle konnten nicht geladen werden" error={error} onRetry={onRetry} />;
  }
  return (
    <div className="max-w-2xl">
      <p>LM Studio läuft nicht.</p>
      <p className="mt-1 text-[0.933rem] text-muted">
        Darin läuft die KI, die Dokumente liest, auswertet und Fragen im Chat beantwortet. Neue Dokumente warten so
        lange. Danach wählst du hier das Modell.
      </p>
      <Button variant="outline" size="sm" className="mt-4" disabled={start.isPending} onClick={() => start.mutate()}>
        <Play className="h-4 w-4" aria-hidden="true" />
        {start.isPending ? "Startet …" : "LM Studio starten"}
      </Button>
      {start.isError && <ErrorState className="mt-4" title="Nicht gestartet" error={start.error} />}
    </div>
  );
}
