import { Check, FileText } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { Link } from "react-router-dom";
import { ConfirmDelete } from "@/components/ui/ConfirmDelete";
import { DatePicker } from "@/components/ui/DatePicker";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { useConfirmEvent, useDeleteEvent, useSaveEvent } from "@/features/calendar/queries";
import type { CalendarEvent } from "@/features/calendar/types";

interface EventDialogProps {
  /** `null`: neuer Termin */
  event: CalendarEvent | null;
  /** Vorgeschlagener Tag für einen neuen Termin */
  day: string;
  onClose: () => void;
}

type Draft = Record<"title" | "day" | "start" | "end" | "place" | "note", string>;

const FIELDS = ["title", "day", "start", "end", "place", "note"] as const;

function toDraft(event: CalendarEvent | null, day: string): Draft {
  const draft: Draft = { title: "", day, start: "", end: "", place: "", note: "" };
  if (event) for (const key of FIELDS) draft[key] = event[key] ?? "";
  return draft;
}

function problemOf({ title, day, start, end }: Draft): string | null {
  if (!title.trim() || !day) return "Titel und Tag fehlen noch.";
  if (end && !start) return "Eine Endzeit braucht auch eine Startzeit.";
  if (end && end <= start) return "Die Endzeit muss nach der Startzeit liegen.";
  return null;
}

/** Termin anlegen, ändern oder löschen, auch von der KI erkannte. */
export function EventDialog({ event, day, onClose }: EventDialogProps) {
  const save = useSaveEvent();
  const [draft, setDraft] = useState(() => toDraft(event, day));
  const problem = problemOf(draft);

  function onSubmit(submit: FormEvent) {
    submit.preventDefault();
    if (problem) return;
    const input = {
      title: draft.title.trim(),
      day: draft.day,
      start: draft.start || null,
      end: draft.end || null,
      place: draft.place.trim() || null,
      note: draft.note.trim() || null,
    };
    save.mutate({ id: event?.id, input }, { onSuccess: onClose });
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent title={event ? "Termin bearbeiten" : "Neuer Termin"}>
        <form onSubmit={onSubmit} className="grid grid-cols-2 gap-4">
          {event && <EventOrigin event={event} onClose={onClose} />}
          <EventFields draft={draft} onChange={(changes) => setDraft({ ...draft, ...changes })} />
          {problem && draft.title && <p className="col-span-2 text-[0.867rem] text-danger">{problem}</p>}
          {save.isError && (
            <ErrorState className="col-span-2" title="Der Termin wurde nicht gespeichert" error={save.error} />
          )}
          <DialogFooter className="col-span-2 mt-2">
            {event && <DeleteEvent id={event.id} onClose={onClose} />}
            <Button variant="outline" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" disabled={problem !== null || save.isPending}>
              Speichern
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function DeleteEvent({ id, onClose }: { id: number; onClose: () => void }) {
  const remove = useDeleteEvent();
  return (
    <div className="md:mr-auto">
      <ConfirmDelete busy={remove.isPending} onDelete={() => remove.mutate(id, { onSuccess: onClose })} />
      {remove.isError && <p className="text-[0.867rem] text-danger">Nicht gelöscht: {remove.error.message}</p>}
    </div>
  );
}

/** Woher ein erkannter Termin kommt und ob er geprüft werden soll. */
function EventOrigin({ event, onClose }: { event: CalendarEvent; onClose: () => void }) {
  const confirm = useConfirmEvent();
  if (event.source === "manuell") return null;
  return (
    <div className="col-span-2 text-[0.933rem] text-muted">
      <p>
        {event.needs_review ? <span className="font-medium text-warn">Bitte prüfen</span> : "Von der KI erkannt"}
        {event.explanation && event.needs_review && <> · {event.explanation}</>}
      </p>
      <div className="mt-2 flex flex-wrap gap-2">
        {event.needs_review && (
          <Button
            variant="outline"
            size="sm"
            disabled={confirm.isPending}
            onClick={() => confirm.mutate(event.id, { onSuccess: onClose })}
          >
            <Check className="h-4 w-4" aria-hidden="true" />
            Stimmt so
          </Button>
        )}
        {event.paperless_doc_id && (
          <Button asChild variant="outline" size="sm">
            <Link to={`/dokumente/${event.paperless_doc_id}`}>
              <FileText className="h-4 w-4" aria-hidden="true" />
              Dokument öffnen
            </Link>
          </Button>
        )}
      </div>
    </div>
  );
}

function EventFields({ draft, onChange }: { draft: Draft; onChange: (changes: Partial<Draft>) => void }) {
  const id = useId();
  const input = (key: keyof Draft, label: string, type: "text" | "time", className?: string) => (
    <div className={className}>
      <Label htmlFor={`${id}-${key}`}>{label}</Label>
      <Input
        id={`${id}-${key}`}
        type={type}
        value={draft[key]}
        maxLength={type === "text" ? 2000 : undefined}
        onChange={(event) => onChange({ [key]: event.target.value })}
      />
    </div>
  );
  return (
    <>
      {input("title", "Titel", "text", "col-span-2")}
      <div className="col-span-2">
        <Label htmlFor={`${id}-tag`}>Tag</Label>
        <DatePicker id={`${id}-tag`} label="Tag" value={draft.day} onChange={(day) => onChange({ day })} />
      </div>
      {input("start", "Beginn", "time", "min-w-0")}
      {input("end", "Ende", "time", "min-w-0")}
      <p className="col-span-2 -mt-2 text-[0.8rem] text-faint">Ohne Beginn gilt der Termin für den ganzen Tag.</p>
      {input("place", "Ort", "text", "col-span-2")}
      {input("note", "Notiz", "text", "col-span-2")}
    </>
  );
}
