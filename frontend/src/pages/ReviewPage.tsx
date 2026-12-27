/**
 * Prüfen (Review): von der KI erkannte Angaben kontrollieren.
 * Die Daten kommen aus GET /api/review (Typ, Felder, Fristen je gelesenem Upload).
 * Entscheidungen leben nur in dieser Seite: Speichern und Rückschreiben nach Paperless folgen in Meilenstein 3.
 */

import { CalendarPlus, CheckCheck, ChevronLeft, ChevronRight, ExternalLink, LoaderCircle } from "lucide-react";
import { type ReactNode, useEffect, useMemo, useRef, useState } from "react";
import { documentFileUrl } from "../api/endpoints";
import type { ReviewItem } from "../api/types";
import { ReviewFieldRow } from "../components/review";
import { EmptyState, ErrorState, LoadingState } from "../components/states";
import { Button, PageHeader, SectionTitle } from "../components/ui";
import { useDocumentTypes, useReview, useUploads } from "../hooks/queries";
import { cn } from "../lib/cn";
import { URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "../lib/due";
import { formatDate } from "../lib/format";
import { isRecentlyBusy } from "../lib/polling";
import { type Decision, OPEN, type ReviewDocument, ampelFor, sortByAttention } from "../lib/review";

type Decisions = Partial<Record<string, Partial<Record<string, Decision>>>>;

/** Antwort des Backends in das Datenmodell der Prüfansicht übersetzen. */
export function toReviewDocument(item: ReviewItem): ReviewDocument {
  return {
    id: String(item.upload_id),
    titel: item.titel,
    dateiname: item.filename,
    paperlessDocId: item.paperless_doc_id,
    felder: item.felder,
    fristen: item.fristen.map((deadline, index) => ({
      key: `${index}`,
      beschreibung: deadline.beschreibung,
      faellig_am: deadline.faellig_am,
      quelle: deadline.quelle,
      regel: deadline.regel,
      berechnung: deadline.berechnung,
    })),
    gekuerzt: item.truncated,
    modell: item.model,
  };
}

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

function ReviewQueue({ queue, note }: { queue: ReviewDocument[]; note: ReactNode }) {
  // Position über die ID merken, nicht über den Index: neue Auswertungen kommen vorne dazu
  const [currentId, setCurrentId] = useState<string>(() => queue[0].id);
  const found = queue.findIndex((document) => document.id === currentId);
  const index = found === -1 ? 0 : found;
  const [decisions, setDecisions] = useState<Decisions>({});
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

      {note}
      <p role="note" className="text-[0.9rem] text-muted">
        Von der KI erkannt{current.modell ? ` (${current.modell})` : ""}. Entscheidungen werden noch nicht gespeichert
        und ändern nichts in Paperless.
        {current.gekuerzt && " Das Dokument war lang, die KI hat nur den Anfang gesehen."}
      </p>

      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,4fr)_minmax(0,6fr)]">
        <section aria-label="Original">
          <p className="font-semibold">{current.titel}</p>
          <p className="num mb-3 text-[0.875rem] text-muted">{current.dateiname}</p>
          <OriginalPreview document={current} />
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

          <Button className="mt-5" variant="primary" disabled={openSafe.length === 0} onClick={acceptAllSafe}>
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

/** Das echte Dokument aus Paperless (über das eigene Backend), wie in der Detailansicht. */
function OriginalPreview({ document }: { document: ReviewDocument }) {
  if (document.paperlessDocId === null) {
    return (
      <p className="border border-line bg-surface p-6 text-muted">
        Paperless importiert das Dokument noch. Die Vorschau folgt.
      </p>
    );
  }
  const url = documentFileUrl(document.paperlessDocId);
  return (
    <figure>
      <div className="overflow-hidden border border-line bg-surface">
        {/* Immer iframe: Paperless liefert für Bilder ein Archiv-PDF, das ein <img> nicht zeigt */}
        <iframe src={url} title={`Vorschau von ${document.titel}`} className="h-[70vh] min-h-96 w-full" />
      </div>
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex min-h-11 items-center gap-1 text-[0.867rem] text-accent underline underline-offset-4"
      >
        In neuem Tab öffnen
        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
      </a>
    </figure>
  );
}
