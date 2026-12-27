import { useState } from "react";
import { DatePicker } from "@/components/ui/DatePicker";
import { TypeSelect } from "@/components/ui/TypeSelect";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { shownValue } from "@/features/records/fields";
import type { RecordField } from "@/features/records/types";

interface FieldEditorProps {
  field: RecordField;
  /** Erlaubte Dokumenttypen, nur für die Angabe „Typ“ */
  typeNames: string[];
  saving: boolean;
  onSave: (value: string) => void;
  onCancel: () => void;
}

/** Eingabe passend zur Art der Angabe: Kalender, Typauswahl oder Text. */
export function FieldEditor({ field, typeNames, saving, onSave, onCancel }: FieldEditorProps) {
  const shown = shownValue(field) ?? "";
  // „Ende Januar“ kann der Kalender nicht zeigen, dann beginnt er leer
  const usable = field.kind !== "date" || /^\d{4}-\d{2}-\d{2}$/.test(shown);
  const [draft, setDraft] = useState(usable ? shown : "");
  return (
    <form
      className="mt-1.5 flex flex-wrap items-center gap-2"
      onSubmit={(event) => {
        event.preventDefault();
        if (draft.trim()) onSave(draft.trim());
      }}
    >
      <div className="min-w-48 flex-1">
        <EditorInput field={field} typeNames={typeNames} draft={draft} onChange={setDraft} onCancel={onCancel} />
      </div>
      <Button type="submit" size="sm" disabled={!draft.trim() || saving}>
        Speichern
      </Button>
      <Button size="sm" variant="ghost" onClick={onCancel}>
        Abbrechen
      </Button>
    </form>
  );
}

interface EditorInputProps {
  field: RecordField;
  typeNames: string[];
  draft: string;
  onChange: (value: string) => void;
  onCancel: () => void;
}

function EditorInput({ field, typeNames, draft, onChange, onCancel }: EditorInputProps) {
  const label = `${field.label} ändern`;
  if (field.kind === "type") {
    return <TypeSelect label={label} value={draft || null} options={typeNames} onChange={onChange} />;
  }
  if (field.kind === "date") {
    return <DatePicker id={`field-${field.key}`} label={label} value={draft} onChange={onChange} />;
  }
  return (
    <Input
      autoFocus
      aria-label={label}
      inputMode={field.kind === "amount" ? "decimal" : undefined}
      value={draft}
      onChange={(event) => onChange(event.target.value)}
      onKeyDown={(event) => {
        if (event.key === "Escape") onCancel();
      }}
    />
  );
}
