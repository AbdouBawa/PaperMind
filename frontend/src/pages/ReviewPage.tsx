/**
 * Prüfen (Review): Hülle mit Beispieldaten.
 * Zeigt, wie erkannte Felder in Meilenstein 2 geprüft werden. Nichts wird gespeichert.
 */

import { CalendarPlus, CheckCheck, ChevronLeft, ChevronRight } from "lucide-react";
import { useMemo, useRef, useState } from "react";
import { ReviewFieldRow } from "../components/review";
import { Button, PageHeader, SectionTitle } from "../components/ui";
import { cn } from "../lib/cn";
import { URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "../lib/due";
import { formatDate } from "../lib/format";
import { type Decision, OPEN, type ReviewDocument, ampelFor, sortByAttention } from "../lib/review";
import { REVIEW_SAMPLES } from "../lib/reviewSamples";

type Decisions = Record<string, Record<string, Decision>>;

export function ReviewPage() {
  const queue = REVIEW_SAMPLES;
  const [index, setIndex] = useState(0);
  const [decisions, setDecisions] = useState<Decisions>({});
  const [calendarNote, setCalendarNote] = useState<string | null>(null);
  const rowRefs = useRef(new Map<string, HTMLDivElement>());

  const current = queue[index];
  const currentDecisions = decisions[current.id] ?? {};
  const decisionFor = (key: string): Decision => currentDecisions[key] ?? OPEN;

  const sorted = useMemo(() => sortByAttention(current.felder), [current]);
  const attention = sorted.filter((field) => ampelFor(field) !== "gruen");
  const safe = sorted.filter((field) => ampelFor(field) === "gruen");
  const openSafe = safe.filter((field) => decisionFor(field.key).art === "offen");
  const openCount = current.felder.filter((field) => decisionFor(field.key).art === "offen").length;
  // „Zu prüfen“ zählt Dokumente, bei denen noch mindestens ein Feld offen ist
  const pendingDocuments = queue.filter((document) =>
    document.felder.some((field) => (decisions[document.id]?.[field.key] ?? OPEN).art === "offen"),
  ).length;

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
    setIndex((value) => Math.min(queue.length - 1, Math.max(0, value + step)));
    setCalendarNote(null);
  }

  const setRowRef = (key: string) => (element: HTMLDivElement | null) => {
    if (element) rowRefs.current.set(key, element);
    else rowRefs.current.delete(key);
  };

  return (
    <>
      <PageHeader
        title={`Zu prüfen (${pendingDocuments})`}
        description="Erkannte Angaben kontrollieren, bevor sie ins Archiv geschrieben werden."
        actions={
          <>
            <Button size="sm" disabled={index === 0} onClick={() => go(-1)}>
              <ChevronLeft className="h-4 w-4" aria-hidden="true" />
              Vorheriges
            </Button>
            <span className="num px-1 text-[0.867rem] text-muted">
              {index + 1} / {queue.length}
            </span>
            <Button size="sm" disabled={index === queue.length - 1} onClick={() => go(1)}>
              Nächstes
              <ChevronRight className="h-4 w-4" aria-hidden="true" />
            </Button>
          </>
        }
      />

      <p role="note" className="text-[0.9rem] text-muted">
        <span className="font-semibold text-ink">Vorschau:</span> frei erfundene Beispieldaten. Die Erkennung kommt mit KI in
        Meilenstein 2, Entscheidungen werden nicht gespeichert und ändern nichts in Paperless.
      </p>

      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,4fr)_minmax(0,6fr)]">
        <section aria-label="Original">
          <p className="font-semibold">{current.titel}</p>
          <p className="num mb-3 text-[0.875rem] text-muted">{current.dateiname}</p>
          <SamplePage document={current} />
        </section>

        <section aria-label="Erkannte Felder">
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
              />
            ))}
          </div>

          {/* Sichere Felder sind eingeklappt, damit der Blick auf den unsicheren bleibt */}
          <details className="group mt-4">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-3 border-b border-line py-2.5">
              <span className="flex items-center gap-2 font-medium">
                <ChevronRight className="h-4 w-4 text-faint transition-transform duration-150 group-open:rotate-90" aria-hidden="true" />
                Sichere Felder <span className="num text-muted">({safe.length})</span>
              </span>
              <span className="text-[0.867rem] text-muted">
                {openSafe.length === 0 ? "alle übernommen oder entschieden" : `${openSafe.length} noch offen`}
              </span>
            </summary>
            {safe.map((field) => (
              <ReviewFieldRow key={`${current.id}-${field.key}`} field={field} decision={decisionFor(field.key)} onDecide={decide} />
            ))}
          </details>

          <Button className="mt-5" variant="primary" disabled={openSafe.length === 0} onClick={acceptAllSafe}>
            <CheckCheck className="h-4 w-4" aria-hidden="true" />
            Alle grünen übernehmen
          </Button>

          <p className="mt-5 text-[0.875rem] text-muted">
            Tastatur: <kbd className="rounded bg-raised px-1 font-sans">Tab</kbd> springt zum nächsten unsicheren Feld,{" "}
            <kbd className="rounded bg-raised px-1 font-sans">Enter</kbd> übernimmt, <kbd className="rounded bg-raised px-1 font-sans">E</kbd> ändert,{" "}
            <kbd className="rounded bg-raised px-1 font-sans">Entf</kbd> verwirft.
          </p>
        </section>
      </div>

      <section className="mt-14" aria-label="Erkannte Fristen">
        <SectionTitle>Erkannte Fristen</SectionTitle>
        <ul className="border-t border-line">
          {current.fristen.map((deadline) => {
            const urgency = dueUrgency(deadline.faellig_am);
            return (
              <li key={deadline.key} className="flex flex-wrap items-center justify-between gap-3 border-b border-line py-3">
                <div className="min-w-0">
                  <p>{deadline.beschreibung}</p>
                  <p className="mt-0.5 text-[0.867rem]">
                    <span className={cn("num", URGENCY_TEXT_CLASS[urgency])}>
                      {formatDate(deadline.faellig_am)} · {dueLabel(deadline.faellig_am)}
                    </span>
                    {deadline.quelle && <span className="text-faint"> · {deadline.quelle}</span>}
                  </p>
                </div>
                <Button
                  size="sm"
                  onClick={() => setCalendarNote(`„${deadline.beschreibung}“: Der Kalender-Export (.ics) ist noch eine Attrappe und kommt in Meilenstein 2.`)}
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

/** Gezeichnete Beispielseite anstelle eines echten Scans. */
function SamplePage({ document }: { document: ReviewDocument }) {
  return (
    <figure>
      <div className="mx-auto aspect-[1/1.414] w-full max-w-md overflow-hidden rounded-md bg-paper px-[9%] py-[10%] text-paper-ink shadow-[0_6px_16px_rgb(25_40_20/0.22)]">
        {document.vorschau.map((line, lineIndex) =>
          line === "" ? (
            <div key={lineIndex} className="h-[4%]" />
          ) : (
            <p
              key={lineIndex}
              className={cn(
                "leading-snug",
                lineIndex === 0 ? "text-[0.933rem] font-semibold" : "text-[0.733rem]",
                lineIndex === 3 && "text-[0.867rem] font-semibold",
              )}
            >
              {line}
            </p>
          ),
        )}
        <div className="mt-[8%] space-y-[3%]" aria-hidden="true">
          {[92, 100, 96, 78, 100, 88, 60].map((width, barIndex) => (
            <div key={barIndex} className="h-1.5 rounded-full bg-paper-line" style={{ width: `${width}%` }} />
          ))}
        </div>
      </div>
    </figure>
  );
}
