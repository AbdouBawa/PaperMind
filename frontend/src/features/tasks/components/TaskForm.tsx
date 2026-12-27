import { Plus } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown } from "@/components/ui/Dropdown";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { PRIORITY_OPTIONS } from "@/features/tasks/priority";
import { useCreateTask } from "@/features/tasks/queries";
import type { TaskPriority } from "@/features/tasks/types";

/** Formular zum manuellen Anlegen einer Aufgabe, optional an ein Dokument gebunden. */
export function TaskForm({ documentId }: { documentId?: number }) {
  const formId = useId();
  const create = useCreateTask();
  const [description, setDescription] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [priority, setPriority] = useState<TaskPriority>("mittel");

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    const text = description.trim();
    if (!text) return;
    create.mutate(
      { description: text, due_date: dueDate || null, priority, paperless_doc_id: documentId ?? null },
      {
        onSuccess: () => {
          setDescription("");
          setDueDate("");
          setPriority("mittel");
        },
      },
    );
  }

  return (
    <form onSubmit={onSubmit} className="mt-4" aria-label="Aufgabe anlegen">
      <div className="grid grid-cols-2 items-end gap-3 sm:grid-cols-[minmax(0,1fr)_9.5rem_7.5rem_auto]">
        <div className="col-span-2 sm:col-span-1">
          <Label htmlFor={`${formId}-text`}>Neue Aufgabe</Label>
          <Input
            id={`${formId}-text`}
            value={description}
            maxLength={500}
            placeholder="Was ist zu tun?"
            onChange={(event) => setDescription(event.target.value)}
          />
        </div>
        <div>
          <Label htmlFor={`${formId}-frist`}>Fällig am</Label>
          <DatePicker id={`${formId}-frist`} label="Fällig am" value={dueDate} onChange={setDueDate} />
        </div>
        <div>
          <Label htmlFor={`${formId}-prio`}>Priorität</Label>
          <Dropdown
            id={`${formId}-prio`}
            label="Priorität"
            value={priority}
            options={PRIORITY_OPTIONS}
            onChange={setPriority}
          />
        </div>
        <Button
          variant="outline"
          type="submit"
          className="col-span-2 sm:col-span-1"
          disabled={!description.trim() || create.isPending}
        >
          <Plus className="h-4 w-4" aria-hidden="true" />
          Anlegen
        </Button>
      </div>
      {create.isError && (
        <ErrorState className="mt-3" title="Die Aufgabe konnte nicht angelegt werden" error={create.error} />
      )}
    </form>
  );
}
