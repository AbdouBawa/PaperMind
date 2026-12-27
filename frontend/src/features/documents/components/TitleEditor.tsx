import { Check, Pencil, X } from "lucide-react";
import { type FormEvent, useState } from "react";
import { IconButton } from "@/components/ui/basics";
import { Input } from "@/components/ui/input";

interface TitleEditorProps {
  title: string;
  saving: boolean;
  onSave: (title: string) => Promise<unknown>;
}

/** Titel mit Stift-Knopf. Enter speichert, Escape bricht ab. */
export function TitleEditor({ title, saving, onSave }: TitleEditorProps) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(title);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const next = draft.trim();
    if (!next || next === title) {
      setEditing(false);
      return;
    }
    try {
      await onSave(next);
      setEditing(false);
    } catch {
      // Die Fehlermeldung zeigt die Seite an, das Feld bleibt zum Korrigieren offen
    }
  }

  if (!editing) {
    return (
      <header className="mb-8 flex items-start gap-2 border-b border-line pb-6">
        <h1 className="min-w-0 break-words font-serif text-[1.75rem] font-medium leading-tight sm:text-[2.125rem]">
          {title}
        </h1>
        <IconButton
          label="Titel ändern"
          className="mt-0.5"
          onClick={() => {
            setDraft(title);
            setEditing(true);
          }}
        >
          <Pencil className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </header>
    );
  }
  return (
    <form onSubmit={(event) => void submit(event)} className="mb-8 flex items-center gap-2 border-b border-line pb-6">
      <Input
        autoFocus
        aria-label="Titel"
        value={draft}
        maxLength={128}
        disabled={saving}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setEditing(false);
        }}
        className="h-11 font-serif text-[1.2rem] font-medium"
      />
      <IconButton label="Titel speichern" type="submit" disabled={saving || !draft.trim()} className="text-accent">
        <Check className="h-4 w-4" aria-hidden="true" />
      </IconButton>
      <IconButton label="Abbrechen" disabled={saving} onClick={() => setEditing(false)}>
        <X className="h-4 w-4" aria-hidden="true" />
      </IconButton>
    </form>
  );
}
