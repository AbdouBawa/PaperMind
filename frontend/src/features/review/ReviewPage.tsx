/**
 * Prüfen (Review): nur Dokumente, bei denen Typ, Absender, Datum oder Person fehlt oder unsicher ist.
 * Jede Entscheidung wird sofort gespeichert. Ist alles entschieden, verschwindet das Dokument aus der Liste.
 */

import { LoaderCircle } from "lucide-react";
import { PageHeader } from "@/components/ui/basics";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { ReviewQueue } from "@/features/review/components/ReviewQueue";
import { WaitingStacks } from "@/features/splitting/components/WaitingStacks";
import { isRecentlyBusy } from "@/features/uploads/polling";
import { useStacks } from "@/features/splitting/queries";
import { useUploads } from "@/features/uploads/queries";
import { useReview } from "./queries";

export function ReviewPage() {
  const review = useReview();
  // Was noch gelesen oder ausgewertet wird, steht nicht in /api/review. Die Uploads fragen nach, solange etwas läuft.
  const uploads = useUploads(20);
  // Zeitpunkt der letzten Abfrage statt der Uhr: Beim Zeichnen darf sich der Wert nicht von selbst ändern
  const stacks = useStacks().data?.length ?? 0;
  const busy = uploads.data?.filter((upload) => isRecentlyBusy(upload, uploads.dataUpdatedAt)).length ?? 0;
  const busyNote =
    busy > 0 ? (
      <p role="status" className="mb-6 flex items-center gap-1.5 text-[0.867rem] text-warn">
        <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
        {busy === 1
          ? "1 Dokument wird noch gelesen oder ausgewertet und erscheint danach hier von selbst."
          : `${busy} Dokumente werden noch gelesen oder ausgewertet und erscheinen danach hier von selbst.`}
      </p>
    ) : null;

  if (review.isPending) return <LoadingState label="Lädt die erkannten Angaben" />;
  // Scheitert nur ein späteres Neuladen, bleiben Liste und Entscheidungen stehen (sonst gingen sie verloren)
  if (review.isError && !review.data) {
    return (
      <ErrorState
        error={review.error}
        title="Die Prüfliste konnte nicht geladen werden"
        onRetry={() => void review.refetch()}
      />
    );
  }
  if (review.data.length === 0) {
    return (
      <>
        <PageHeader
          title={`Zu prüfen (${stacks})`}
          description="Hier steht nur, was die KI nicht sicher erkannt hat."
        />
        {busyNote}
        <WaitingStacks />
        {stacks === 0 && (
          <EmptyState title="Nichts zu prüfen">
            Sichere Angaben stehen schon am Dokument. Fehlt nach dem Hochladen etwas oder ist es unsicher, erscheint das
            Dokument hier.
          </EmptyState>
        )}
      </>
    );
  }
  return (
    <ReviewQueue
      queue={review.data}
      stacks={stacks}
      note={
        <>
          {busyNote}
          <WaitingStacks />
        </>
      }
    />
  );
}
