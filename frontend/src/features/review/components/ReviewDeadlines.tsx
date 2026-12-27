import { SectionTitle } from "@/components/ui/basics";
import type { ReviewDeadline } from "@/features/review/types";
import { URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "@/features/tasks/due";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";

/** Fristen, die die KI im Dokument gefunden hat. */
export function ReviewDeadlines({ deadlines }: { deadlines: ReviewDeadline[] }) {
  return (
    <section className="mt-14" aria-label="Erkannte Fristen">
      <SectionTitle>Erkannte Fristen</SectionTitle>
      <ul className="border-t border-line">
        {deadlines.length === 0 && <li className="border-b border-line py-3 text-muted">Keine Fristen erkannt.</li>}
        {deadlines.map((deadline) => (
          <li key={`${deadline.beschreibung}-${deadline.faellig_am}`} className="border-b border-line py-3">
            <p>{deadline.beschreibung}</p>
            <p className="mt-0.5 text-[0.867rem]">
              {deadline.faellig_am ? (
                <span className={cn("num", URGENCY_TEXT_CLASS[dueUrgency(deadline.faellig_am)])}>
                  {formatDate(deadline.faellig_am)} · {dueLabel(deadline.faellig_am)}
                </span>
              ) : (
                <span className="text-muted">{deadline.regel ?? "ohne Datum"}</span>
              )}
              {deadline.quelle && <span className="text-faint"> · {deadline.quelle}</span>}
            </p>
            {deadline.berechnung && <p className="mt-0.5 text-[0.8rem] text-faint">Berechnet: {deadline.berechnung}</p>}
          </li>
        ))}
      </ul>
    </section>
  );
}
