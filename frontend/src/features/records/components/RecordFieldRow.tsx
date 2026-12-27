import { Check, Pencil, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { ampelFor, formatValue, originText, shownValue } from "@/features/records/fields";
import { useDecideField } from "@/features/records/queries";
import type { RecordField } from "@/features/records/types";
import { cn } from "@/lib/cn";
import { ConfidenceDot } from "./ConfidenceDot";
import { FieldEditor } from "./FieldEditor";

interface RecordFieldRowProps {
  uploadId: number;
  field: RecordField;
  typeNames: string[];
  /** Meldet geöffnete (+1) und geschlossene (−1) Eingaben. Muss über alle Zeichnungen dieselbe Funktion sein */
  onEditing?: (change: 1 | -1) => void;
}

/** Eine Angabe mit Übernehmen, Ändern und Verwerfen. Jede Entscheidung wird sofort gespeichert. */
export function RecordFieldRow({ uploadId, field, typeNames, onEditing }: RecordFieldRowProps) {
  const [editing, setEditing] = useState(false);
  const decide = useDecideField(uploadId);
  // Als Effekt: Nach dem Speichern verschwindet die Zeile manchmal, bevor sie sich selbst schließen kann
  useEffect(() => {
    if (!editing || !onEditing) return;
    onEditing(1);
    return () => onEditing(-1);
  }, [editing, onEditing]);
  const shown = shownValue(field);
  const save = (value: string | null) =>
    decide.mutate({ key: field.key, value }, { onSuccess: () => setEditing(false) });

  return (
    <div
      role="group"
      aria-label={field.label}
      data-field={field.key}
      className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 border-b border-line py-3"
    >
      <ConfidenceDot ampel={ampelFor(field)} className="mt-1.5" />
      <div className="min-w-0">
        <p className="text-[0.875rem] text-muted">{field.label}</p>
        {editing ? (
          <FieldEditor
            field={field}
            typeNames={typeNames}
            saving={decide.isPending}
            onSave={save}
            onCancel={() => setEditing(false)}
          />
        ) : (
          <>
            <p className={cn("mt-0.5 break-words text-[1.0625rem] font-medium", !shown && "text-faint")}>
              {shown ? formatValue(field.kind, shown) : "nicht erkannt"}
            </p>
            <p className="mt-0.5 text-[0.8rem] text-faint">{originText(field)}</p>
            <FieldActions field={field} busy={decide.isPending} onSave={save} onEdit={() => setEditing(true)} />
          </>
        )}
        {decide.isError && <ErrorState className="mt-2" title="Nicht gespeichert" error={decide.error} />}
      </div>
    </div>
  );
}

interface FieldActionsProps {
  field: RecordField;
  busy: boolean;
  onSave: (value: string | null) => void;
  onEdit: () => void;
}

function FieldActions({ field, busy, onSave, onEdit }: FieldActionsProps) {
  const { open, proposal, value } = field;
  return (
    <div className="mt-2 flex flex-wrap items-center gap-1.5">
      {open && proposal !== null && (
        <Button variant="outline" size="sm" disabled={busy} onClick={() => onSave(proposal)}>
          <Check className="h-3.5 w-3.5" aria-hidden="true" />
          Übernehmen
        </Button>
      )}
      {/* Die KI sieht etwas anderes als das, was gilt, z. B. einen anderen Typ als beim Hochladen gewählt */}
      {open && value !== null && value !== proposal && (
        <Button variant="outline" size="sm" disabled={busy} onClick={() => onSave(value)}>
          „{formatValue(field.kind, value)}“ behalten
        </Button>
      )}
      <Button size="sm" variant="ghost" disabled={busy} onClick={onEdit}>
        <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
        {shownValue(field) ? "Ändern" : "Eintragen"}
      </Button>
      {(open || value !== null) && field.kind !== "type" && (
        <Button size="sm" variant="ghost" disabled={busy} onClick={() => onSave(null)}>
          <X className="h-3.5 w-3.5" aria-hidden="true" />
          {open && proposal === null ? "Gibt es nicht" : "Verwerfen"}
        </Button>
      )}
    </div>
  );
}
