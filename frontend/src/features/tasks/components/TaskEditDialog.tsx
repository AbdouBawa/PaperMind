import { type FormEvent, useId, useState } from "react";
import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown } from "@/components/ui/Dropdown";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { PRIORITY_OPTIONS } from "@/features/tasks/priority";
import { useUpdateTask } from "@/features/tasks/queries";
import type { Task } from "@/features/tasks/types";

/** Text, Datum und Priorität ändern. Speichern gilt auch als geprüft. */
export function TaskEditDialog({ task, onClose }: { task: Task; onClose: () => void }) {
  const formId = useId();
  const update = useUpdateTask();
  const [description, setDescription] = useState(task.description);
  const [dueDate, setDueDate] = useState(task.due_date ?? "");
  const [priority, setPriority] = useState(task.priority);
  const text = description.trim();

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    if (!text) return;
    update.mutate(
      { id: task.id, changes: { description: text, due_date: dueDate || null, priority } },
      { onSuccess: onClose },
    );
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent title="Aufgabe bearbeiten" description={task.needs_review ? task.explanation : undefined}>
        <form onSubmit={onSubmit} className="grid grid-cols-2 gap-4">
          <div className="col-span-2">
            <Label htmlFor={`${formId}-text`}>Was ist zu tun?</Label>
            <Input
              id={`${formId}-text`}
              value={description}
              maxLength={500}
              onChange={(event) => setDescription(event.target.value)}
            />
          </div>
          <div className="min-w-0">
            <Label htmlFor={`${formId}-frist`}>Fällig am</Label>
            <DatePicker id={`${formId}-frist`} label="Fällig am" value={dueDate} onChange={setDueDate} />
          </div>
          <div className="min-w-0">
            <Label htmlFor={`${formId}-prio`}>Priorität</Label>
            <Dropdown
              id={`${formId}-prio`}
              label="Priorität"
              value={priority}
              options={PRIORITY_OPTIONS}
              onChange={setPriority}
            />
          </div>
          {update.isError && (
            <ErrorState
              className="col-span-2"
              title="Die Aufgabe konnte nicht gespeichert werden"
              error={update.error}
            />
          )}
          <DialogFooter className="col-span-2 mt-2">
            <Button type="button" variant="outline" onClick={onClose}>
              Abbrechen
            </Button>
            <Button type="submit" disabled={!text || update.isPending}>
              Speichern
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
