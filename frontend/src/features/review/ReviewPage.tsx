/**
 * Prüfen (Review): von der KI erkannte Angaben kontrollieren.
 * Die Daten kommen aus GET /api/review (Typ, Felder, Fristen je gelesenem Upload).
 * Entscheidungen leben nur in dieser Seite: Speichern und Rückschreiben nach Paperless folgen in Meilenstein 3.
 */

import { LoaderCircle } from "lucide-react";
import { useEffect, useRef } from "react";
import { PageHeader } from "@/components/ui/basics";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { ReviewQueue } from "@/features/review/components/ReviewQueue";
import { isRecentlyBusy } from "@/features/uploads/polling";
import { useUploads } from "@/features/uploads/queries";
import { useReview } from "./queries";
import { toReviewDocument } from "./review";

export function ReviewPage() {
  const review = useReview();
  // Was noch gelesen oder ausgewertet wird, steht nicht in /api/review. Die Uploads fragen nach, solange etwas läuft.
  const uploads = useUploads(20);
  // Zeitpunkt der letzten Abfrage statt der Uhr: Beim Zeichnen darf sich der Wert nicht von selbst ändern
  const busy = uploads.data?.filter((upload) => isRecentlyBusy(upload, uploads.dataUpdatedAt)).length ?? 0;
  const lastBusy = useRef(busy);
  useEffect(() => {
    // Eine Auswertung ist fertig geworden: Prüfliste neu laden
    if (busy < lastBusy.current) void review.refetch();
    lastBusy.current = busy;
  }, [busy, review]);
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
          title="Zu prüfen (0)"
          description="Erkannte Angaben kontrollieren, bevor sie ins Archiv geschrieben werden."
        />
        {busyNote}
        <EmptyState title="Noch nichts zu prüfen">
          Nach dem Hochladen liest die App das Dokument und erkennt Typ, Absender, Datum, Beträge und Fristen. Fertige
          Dokumente erscheinen hier.
        </EmptyState>
      </>
    );
  }
  return <ReviewQueue queue={review.data.map(toReviewDocument)} note={busyNote} />;
}
