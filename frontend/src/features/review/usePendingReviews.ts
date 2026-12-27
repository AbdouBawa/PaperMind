import { useEffect, useRef } from "react";
import { isRecentlyBusy } from "@/features/uploads/polling";
import { useUploads } from "@/features/uploads/queries";
import { useStacks } from "@/features/splitting/queries";
import { useReview } from "./queries";

/** Zahl der Dokumente und Stapel mit offener Entscheidung, für den Reiter. Lädt neu, wenn eine Auswertung fertig wird. */
export function usePendingReviews(): number {
  const { data, refetch } = useReview();
  const stacks = useStacks().data?.length ?? 0;
  // Was noch gelesen oder ausgewertet wird, steht nicht in /api/review. Die Uploads fragen nach, solange etwas läuft.
  const uploads = useUploads(20);
  // Zeitpunkt der letzten Abfrage statt der Uhr: Beim Zeichnen darf sich der Wert nicht von selbst ändern
  const busy = uploads.data?.filter((upload) => isRecentlyBusy(upload, uploads.dataUpdatedAt)).length ?? 0;
  const lastBusy = useRef(busy);
  useEffect(() => {
    if (busy < lastBusy.current) void refetch();
    lastBusy.current = busy;
  }, [busy, refetch]);
  return (data?.length ?? 0) + stacks;
}
