import { FileText } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { Link } from "react-router-dom";
import { ConfirmDelete } from "@/components/ui/ConfirmDelete";
import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown } from "@/components/ui/Dropdown";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { PRIORITY_OPTIONS } from "@/features/tasks/priority";
import { useDeleteTask, useUpdateTask } from "@/features/tasks/queries";
import type { Task } from "@/features/tasks/types";

type Draft = Pick<Task, "description" | "due_date" | "priority" | "status">;

/** Eine Aufgabe ändern, abhaken oder löschen, in der Liste und im Kalender. Speichern gilt auch als geprüft. */
export function TaskEditDialog({ task, onClose }: { task: Task; onClose: () => void }) {
  const update = useUpdateTask();
  const remove = useDeleteTask();
  const [draft, setDraft] = useState<Draft>({
    description: task.description,
    due_date: task.due_date,
    priority: task.priority,
    status: task.status,
  });
  const description = draft.description.trim();
  const busy = update.isPending || remove.isPending;
  const failure = update.error ?? remove.error;

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!description) return;
    const { status, ...rest } = draft;
    // Unverändertes nicht mitschicken: Die Aufgabe kann inzwischen woanders abgehakt sein
    const changes = { ...rest, description, ...(status !== task.status && { status }) };
    update.mutate({ id: task.id, changes }, { onSuccess: onClose });
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent title="Aufgabe bearbeiten" description={task.needs_review ? task.explanation : undefined}>
        <form onSubmit={onSubmit} className="grid grid-cols-2 gap-4">
          <TaskFields draft={draft} onChange={(changes) => setDraft({ ...draft, ...changes })} />
          {task.paperless_doc_id && (
            <Link
              to={`/dokumente/${task.paperless_doc_id}`}
              className="col-span-2 inline-flex min-h-11 items-center gap-1.5 text-accent underline underline-offset-4"
            >
              <FileText className="h-4 w-4" aria-hidden="true" />
              Dokument öffnen
            </Link>
          )}
          {failure && (
            <ErrorState className="col-span-2" title="Die Aufgabe konnte nicht geändert werden" error={failure} />
          )}
          <DialogFooter className="col-span-2 mt-2">
            <div className="md:mr-auto">
              <ConfirmDelete busy={busy} onDelete={() => remove.mutate(task.id, { onSuccess: onClose })} />
            </div>
            <Button variant="outline" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" disabled={!description || busy}>
              Speichern
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

function TaskFields({ draft, onChange }: { draft: Draft; onChange: (changes: Partial<Draft>) => void }) {
  const id = useId();
  return (
    <>
      <div className="col-span-2">
        <Label htmlFor={`${id}-text`}>Was ist zu tun?</Label>
        <Input
          id={`${id}-text`}
          value={draft.description}
          maxLength={500}
          onChange={(event) => onChange({ description: event.target.value })}
        />
      </div>
      <div className="min-w-0">
        <Label htmlFor={`${id}-frist`}>Fällig am</Label>
        <DatePicker
          id={`${id}-frist`}
          label="Fällig am"
          value={draft.due_date ?? ""}
          onChange={(day) => onChange({ due_date: day || null })}
        />
      </div>
      <div className="min-w-0">
        <Label htmlFor={`${id}-prio`}>Priorität</Label>
        <Dropdown
          id={`${id}-prio`}
          label="Priorität"
          value={draft.priority}
          options={PRIORITY_OPTIONS}
          onChange={(priority) => onChange({ priority })}
        />
      </div>
      <div className="col-span-2 flex min-h-11 items-center gap-2.5">
        <Checkbox
          id={`${id}-erledigt`}
          checked={draft.status === "erledigt"}
          onCheckedChange={(checked) => onChange({ status: checked === true ? "erledigt" : "offen" })}
        />
        <label htmlFor={`${id}-erledigt`}>Erledigt</label>
      </div>
    </>
  );
}
