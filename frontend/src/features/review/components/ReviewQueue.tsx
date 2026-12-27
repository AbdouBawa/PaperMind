import { ChevronLeft, ChevronRight } from "lucide-react";
import { type ReactNode, useReducer, useState } from "react";
import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { useDocumentTypes } from "@/features/documents/queries";
import { PersonQuestion } from "@/features/persons/components/PersonQuestion";
import { AcceptAll } from "@/features/records/components/AcceptAll";
import { RecordFieldRow } from "@/features/records/components/RecordFieldRow";
import { openFields } from "@/features/records/fields";
import type { ReviewItem } from "@/features/review/types";
import { OriginalPreview } from "./OriginalPreview";
import { ReviewDeadlines } from "./ReviewDeadlines";

/** Blättert durch die offenen Dokumente. Ein fertig geprüftes fällt weg, dann steht das nächste da. Wartende Stapel zählen mit. */
export function ReviewQueue({ queue, stacks, note }: { queue: ReviewItem[]; stacks: number; note: ReactNode }) {
  // Dokument und Platz merken: Neue Auswertungen kommen vorne dazu, Fertiges fällt weg
  const [place, setPlace] = useState({ id: queue[0].upload_id, index: 0 });
  const found = queue.findIndex((item) => item.upload_id === place.id);
  const index = found === -1 ? Math.min(place.index, queue.length - 1) : found;
  const current = queue[index];

  function go(step: number) {
    const next = Math.min(queue.length - 1, Math.max(0, index + step));
    setPlace({ id: queue[next].upload_id, index: next });
  }

  return (
    <>
      <PageHeader
        title={`Zu prüfen (${queue.length + stacks})`}
        description="Hier steht nur, was die KI nicht sicher erkannt hat. Entscheidungen gelten sofort."
        actions={<QueueButtons index={index} count={queue.length} onStep={go} />}
      />
      {note}
      {current.truncated && (
        <p role="note" className="text-[0.9rem] text-muted">
          Das Dokument war lang, die KI hat nur den Anfang gesehen.
        </p>
      )}
      <div className="mt-8 grid gap-10 lg:grid-cols-[minmax(0,4fr)_minmax(0,6fr)]">
        <section aria-label="Original">
          <p className="font-semibold">{current.title}</p>
          <p className="num mb-3 text-[0.875rem] text-muted">{current.filename}</p>
          <OriginalPreview document={current} />
        </section>
        <ReviewFields key={current.upload_id} item={current} />
      </div>
      <ReviewDeadlines uploadId={current.upload_id} />
    </>
  );
}

function QueueButtons({ index, count, onStep }: { index: number; count: number; onStep: (step: number) => void }) {
  return (
    <>
      <Button variant="outline" size="sm" disabled={index === 0} onClick={() => onStep(-1)}>
        <ChevronLeft className="h-4 w-4" aria-hidden="true" />
        Vorheriges
      </Button>
      <span className="num px-1 text-[0.867rem] text-muted">
        {index + 1} / {count}
      </span>
      <Button variant="outline" size="sm" disabled={index === count - 1} onClick={() => onStep(1)}>
        Nächstes
        <ChevronRight className="h-4 w-4" aria-hidden="true" />
      </Button>
    </>
  );
}

function ReviewFields({ item }: { item: ReviewItem }) {
  const [editing, trackEditing] = useReducer((count: number, change: 1 | -1) => count + change, 0);
  const typeNames = useDocumentTypes().data?.types.map((entry) => entry.name) ?? [];
  const open = openFields(item.fields);
  const settled = item.fields.filter((field) => !field.open);
  const rows = (fields: typeof item.fields) =>
    fields.map((field) => (
      <RecordFieldRow
        key={field.key}
        uploadId={item.upload_id}
        field={field}
        typeNames={typeNames}
        onEditing={trackEditing}
      />
    ));
  return (
    <section aria-label="Erkannte Angaben">
      {item.person?.needs_review && <PersonQuestion link={item.person} />}
      <SectionTitle aside={<span className="num text-[0.867rem] text-muted">{open.length} offen</span>}>
        Unsichere Angaben
      </SectionTitle>
      <AcceptAll uploadId={item.upload_id} fields={item.fields} editing={editing > 0} />
      <div className="border-t border-line-strong">
        {open.length === 0 && <p className="border-b border-line py-3 text-muted">Keine.</p>}
        {rows(open)}
      </div>
      {/* Eingeklappt, damit der Blick auf dem Unsicheren bleibt */}
      <details className="mt-4">
        <summary className="flex min-h-11 cursor-pointer items-center font-medium">
          Schon gespeichert <span className="num ml-1.5 text-muted">({settled.length})</span>
        </summary>
        {rows(settled)}
      </details>
    </section>
  );
}
