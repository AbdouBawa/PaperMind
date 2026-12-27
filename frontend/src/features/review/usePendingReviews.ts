import { useEffect, useRef } from "react";
import { isRecentlyBusy } from "@/features/uploads/polling";
import { useUploads } from "@/features/uploads/queries";
import { useReviewDecisions } from "./decisions";
import { useReview } from "./queries";
import { countPending, toReviewDocument } from "./review";

/** Zahl der Dokumente mit offenen Angaben, für den Reiter. Lädt die Prüfliste neu, wenn eine Auswertung fertig wird. */
export function usePendingReviews(): number {
  const { data, refetch } = useReview();
  const { decisions } = useReviewDecisions();
  // Was noch gelesen oder ausgewertet wird, steht nicht in /api/review. Die Uploads fragen nach, solange etwas läuft.
  const uploads = useUploads(20);
  // Zeitpunkt der letzten Abfrage statt der Uhr: Beim Zeichnen darf sich der Wert nicht von selbst ändern
  const busy = uploads.data?.filter((upload) => isRecentlyBusy(upload, uploads.dataUpdatedAt)).length ?? 0;
  const lastBusy = useRef(busy);
  useEffect(() => {
    if (busy < lastBusy.current) void refetch();
    lastBusy.current = busy;
  }, [busy, refetch]);
  return countPending(data?.map(toReviewDocument) ?? [], decisions);
}
