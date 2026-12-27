import { CalendarPlus, CheckCheck, ChevronLeft, ChevronRight } from "lucide-react";
import { type ReactNode, useMemo, useRef, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { useDocumentTypes } from "@/features/documents/queries";
import { PersonQuestion } from "@/features/persons/components/PersonQuestion";
import { useReviewDecisions } from "@/features/review/decisions";
import {
  type Decision,
  OPEN,
  type ReviewDocument,
  ampelFor,
  countPending,
  sortByAttention,
} from "@/features/review/review";
import { URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "@/features/tasks/due";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";
import { OriginalPreview } from "./OriginalPreview";
import { ReviewFieldRow } from "./ReviewFieldRow";

export function ReviewQueue({ queue, note }: { queue: ReviewDocument[]; note: ReactNode }) {
  // Position über die ID merken, nicht über den Index: neue Auswertungen kommen vorne dazu
  const [currentId, setCurrentId] = useState<string>(() => queue[0].id);
  const found = queue.findIndex((document) => document.id === currentId);
  const index = found === -1 ? 0 : found;
  const { decisions, setDecisions } = useReviewDecisions();
  const [calendarNote, setCalendarNote] = useState<string | null>(null);
  const rowRefs = useRef(new Map<string, HTMLDivElement>());
  // Der Dokumenttyp ist eine feste Auswahl, kein freier Text
  const typeNames = useDocumentTypes().data?.types.map((entry) => entry.name);
  // Ohne geladene Typliste bleibt das Feld vorübergehend Freitext, statt sich gar nicht bestätigen zu lassen
  const optionsFor = (key: string) => (key === "typ" ? typeNames : undefined);

  const current = queue[index];
  const currentDecisions = decisions[current.id] ?? {};
  const decisionFor = (key: string): Decision => currentDecisions[key] ?? OPEN;

  const sorted = useMemo(() => sortByAttention(current.felder), [current]);
  const attention = sorted.filter((field) => ampelFor(field) !== "gruen");
  const safe = sorted.filter((field) => ampelFor(field) === "gruen");
  const openSafe = safe.filter((field) => decisionFor(field.key).art === "offen");
  const openCount = current.felder.filter((field) => decisionFor(field.key).art === "offen").length;

  function decide(key: string, decision: Decision) {
    setDecisions((all) => ({ ...all, [current.id]: { ...all[current.id], [key]: decision } }));
  }

  /** Fokus auf das nächste noch offene unsichere Feld setzen. */
  function focusNextOpen(afterKey: string) {
    const position = attention.findIndex((field) => field.key === afterKey);
    const rest = [...attention.slice(position + 1), ...attention.slice(0, position)];
    const next = rest.find((field) => decisionFor(field.key).art === "offen");
    if (next) rowRefs.current.get(next.key)?.focus();
  }

  function acceptAllSafe() {
    setDecisions((all) => {
      const updated = { ...all[current.id] };
      for (const field of openSafe) updated[field.key] = { art: "uebernommen" };
      return { ...all, [current.id]: updated };
    });
  }

  function go(step: number) {
    setCurrentId(queue[Math.min(queue.length - 1, Math.max(0, index + step))].id);
    setCalendarNote(null);
  }

  const setRowRef = (key: string) => (element: HTMLDivElement | null) => {
    if (element) rowRefs.current.set(key, element);
    else rowRefs.current.delete(key);
  };

  return (
    <>
      <PageHeader
        title={`Zu prüfen (${countPending(queue, decisions)})`}
        description="Erkannte Angaben kontrollieren, bevor sie ins Archiv geschrieben werden."
        actions={
          <>
            <Button variant="outline" size="sm" disabled={index === 0} onClick={() => go(-1)}>
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
              Vorheriges
            </Button>
            <span className="num px-1 text-[0.867rem] text-muted">
              {index + 1} / {queue.length}
            </span>
            <Button variant="outline" size="sm" disabled={index === queue.length - 1} onClick={() => go(1)}>
              Nächstes
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </>
        }
      />

      {note}
      <p role="note" className="text-[0.9rem] text-muted">
        Von der KI erkannt{current.modell ? ` (${current.modell})` : ""}. Die Person wird gespeichert, Entscheidungen zu
        den Feldern noch nicht und ändern nichts in Paperless.
        {current.gekuerzt && " Das Dokument war lang, die KI hat nur den Anfang gesehen."}
      </p>

      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,4fr)_minmax(0,6fr)]">
        <section aria-label="Original">
          <p className="font-semibold">{current.titel}</p>
          <p className="num mb-3 text-[0.875rem] text-muted">{current.dateiname}</p>
          <OriginalPreview document={current} />
        </section>

        <section aria-label="Erkannte Felder">
          {current.person && <PersonQuestion key={current.id} link={current.person} />}
          <SectionTitle
            aside={
              <span className="num text-[0.867rem] text-muted">
                {openCount === 0 ? "alles entschieden" : `${openCount} offen`}
              </span>
            }
          >
            Erkannte Felder
          </SectionTitle>

          <div className="border-t border-line-strong">
            {attention.length === 0 && <p className="border-b border-line py-3 text-muted">Keine unsicheren Felder.</p>}
            {attention.map((field) => (
              <ReviewFieldRow
                key={`${current.id}-${field.key}`}
                ref={setRowRef(field.key)}
                field={field}
                decision={decisionFor(field.key)}
                onDecide={decide}
                onAdvance={focusNextOpen}
                options={optionsFor(field.key)}
              />
            ))}
          </div>

          {/* Sichere Felder sind eingeklappt, damit der Blick auf den unsicheren bleibt */}
          <details className="group mt-4">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-3 border-b border-line py-2.5">
              <span className="flex items-center gap-2 font-medium">
                <ChevronRight
                  className="h-4 w-4 text-faint transition-transform duration-150 group-open:rotate-90"
                  aria-hidden="true"
                />
                Sichere Felder <span className="num text-muted">({safe.length})</span>
              </span>
              <span className="text-[0.867rem] text-muted">
                {openSafe.length === 0 ? "alle übernommen oder entschieden" : `${openSafe.length} noch offen`}
              </span>
            </summary>
            {safe.map((field) => (
              <ReviewFieldRow
                key={`${current.id}-${field.key}`}
                field={field}
                decision={decisionFor(field.key)}
                onDecide={decide}
                options={optionsFor(field.key)}
              />
            ))}
          </details>

          <Button className="mt-5" disabled={openSafe.length === 0} onClick={acceptAllSafe}>
            <CheckCheck className="h-4 w-4" aria-hidden="true" />
            Alle grünen übernehmen
          </Button>

          <p className="mt-5 text-[0.875rem] text-muted">
            Tastatur: <kbd className="rounded bg-raised px-1 font-sans">Tab</kbd> springt zum nächsten unsicheren Feld,{" "}
            <kbd className="rounded bg-raised px-1 font-sans">Enter</kbd> übernimmt,{" "}
            <kbd className="rounded bg-raised px-1 font-sans">E</kbd> ändert,{" "}
            <kbd className="rounded bg-raised px-1 font-sans">Entf</kbd> verwirft.
          </p>
        </section>
      </div>

      <section className="mt-14" aria-label="Erkannte Fristen">
        <SectionTitle>Erkannte Fristen</SectionTitle>
        <ul className="border-t border-line">
          {current.fristen.length === 0 && (
            <li className="border-b border-line py-3 text-muted">Keine Fristen erkannt.</li>
          )}
          {current.fristen.map((deadline) => {
            const urgency = dueUrgency(deadline.faellig_am);
            return (
              <li
                key={deadline.key}
                className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3"
              >
                <div className="min-w-0">
                  <p>{deadline.beschreibung}</p>
                  <p className="mt-0.5 text-[0.867rem]">
                    {deadline.faellig_am ? (
                      <span className={cn("num", URGENCY_TEXT_CLASS[urgency])}>
                        {formatDate(deadline.faellig_am)} · {dueLabel(deadline.faellig_am)}
                      </span>
                    ) : (
                      <span className="text-muted">{deadline.regel ?? "ohne Datum"}</span>
                    )}
                    {deadline.quelle && <span className="text-faint"> · {deadline.quelle}</span>}
                  </p>
                  {deadline.berechnung && (
                    <p className="mt-0.5 text-[0.8rem] text-faint">Berechnet: {deadline.berechnung}</p>
                  )}
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={!deadline.faellig_am}
                  onClick={() =>
                    setCalendarNote(`„${deadline.beschreibung}“: Der Kalender-Export (.ics) kommt in Meilenstein 3.`)
                  }
                >
                  <CalendarPlus className="h-3.5 w-3.5" aria-hidden="true" />
                  In Kalender
                </Button>
              </li>
            );
          })}
        </ul>
        <p role="status" className="mt-3 min-h-5 text-[0.867rem] text-muted">
          {calendarNote}
        </p>
      </section>
    </>
  );
}
