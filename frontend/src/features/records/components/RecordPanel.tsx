import type { ReactNode } from "react";
import { ErrorState } from "@/components/ui/states";
import { PersonPicker } from "@/features/persons/components/PersonPicker";
import { useRecord } from "@/features/records/queries";
import { ApiError } from "@/lib/apiClient";
import { RecordFieldRow } from "./RecordFieldRow";
import { RecordHistory } from "./RecordHistory";
import { SyncNote } from "./SyncNote";

interface RecordPanelProps {
  uploadId: number;
  typeNames: string[];
  /** Steht da, solange es keine Auswertung gibt */
  fallback: ReactNode;
}

/** Alle Angaben eines Dokuments auf der Detailseite, jede direkt korrigierbar, mit Verlauf. */
export function RecordPanel({ uploadId, typeNames, fallback }: RecordPanelProps) {
  const record = useRecord(uploadId);
  if (record.isPending) return <p className="py-3 text-muted">Angaben werden geladen …</p>;
  if (record.isError) {
    if (record.error instanceof ApiError && record.error.status === 404) {
      return (
        <>
          {fallback}
          <p className="py-3 text-muted">Die KI hat dieses Dokument noch nicht ausgewertet.</p>
        </>
      );
    }
    return (
      <ErrorState
        title="Die Angaben konnten nicht geladen werden"
        error={record.error}
        onRetry={() => void record.refetch()}
      />
    );
  }
  const { fields, person } = record.data;
  // Den Titel ändert man oben an der Überschrift
  const shown = fields.filter((field) => field.key !== "titel" && (field.open || field.value !== null));
  const empty = fields.filter((field) => field.key !== "titel" && !field.open && field.value === null);
  const row = (field: (typeof fields)[number]) => (
    <RecordFieldRow key={field.key} uploadId={uploadId} field={field} typeNames={typeNames} />
  );
  return (
    <div>
      <SyncNote record={record.data} />
      <div className="mt-3 border-t border-line-strong">
        {person && (
          <div className="border-b border-line py-3">
            <p className="mb-1.5 text-[0.875rem] text-muted">{person.persons.length > 1 ? "Personen" : "Person"}</p>
            <PersonPicker link={person} />
          </div>
        )}
        {shown.map(row)}
      </div>
      {empty.length > 0 && (
        <details className="mt-3">
          <summary className="flex min-h-11 cursor-pointer items-center text-muted">
            Nicht erkannt ({empty.length})
          </summary>
          {empty.map(row)}
        </details>
      )}
      <RecordHistory record={record.data} />
    </div>
  );
}
