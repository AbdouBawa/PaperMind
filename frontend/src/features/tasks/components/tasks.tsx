/** Aufgaben: Liste mit Abhaken und Löschen sowie das Formular zum Anlegen. */

import { FileText, Plus, Trash2 } from "lucide-react";
import { type FormEvent, useId, useState } from "react";
import { Link } from "react-router-dom";
import type { Task, TaskPriority } from "@/features/tasks/types";
import { useCreateTask, useDeleteTask, useUpdateTask } from "@/features/tasks/queries";
import { cn } from "@/lib/cn";
import { URGENCY_MARK_CLASS, URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "@/features/tasks/due";
import { formatDate } from "@/lib/format";
import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown, type DropdownOption } from "@/components/ui/Dropdown";
import { staggerProps } from "@/components/ui/motion";
import { ErrorState } from "@/components/ui/states";
import { IconButton } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const PRIORITY_OPTIONS: DropdownOption<TaskPriority>[] = [
  { value: "niedrig", label: "niedrig" },
  { value: "mittel", label: "mittel" },
  { value: "hoch", label: "hoch" },
];

const PRIORITY_LABELS: Record<TaskPriority, string> = { niedrig: "niedrig", mittel: "mittel", hoch: "hoch" };

interface TaskRowProps {
  task: Task;
  /** Heute, nur für Tests überschreibbar */
  today?: Date;
  /** Verweis auf das Dokument zeigen (auf der Detailseite überflüssig) */
  showDocumentLink?: boolean;
  onToggle: (task: Task) => void;
  onDelete: (task: Task) => void;
  busy?: boolean;
  /** Position in der Liste, nur für das gestaffelte Einblenden */
  intro?: { enabled: boolean; index: number };
}

export function TaskRow({ task, today, showDocumentLink = true, onToggle, onDelete, busy, intro }: TaskRowProps) {
  const checkboxId = useId();
  const done = task.status === "erledigt";
  const urgency = dueUrgency(task.due_date, task.status, today);

  return (
    <li
      className={cn("flex items-start gap-3 border-b border-line py-3", intro?.enabled && "stagger-in")}
      style={intro?.enabled ? staggerProps(true, intro.index).style : undefined}
      data-urgency={urgency}
    >
      {/* Farbmarke links: überfällig rot, diese Woche gelb, sonst neutral */}
      <span
        className={cn(
          "mt-1 h-4 w-0.5 shrink-0 rounded-full transition-colors duration-150",
          URGENCY_MARK_CLASS[urgency],
        )}
        aria-hidden="true"
      />
      <Checkbox
        id={checkboxId}
        checked={done}
        disabled={busy}
        onCheckedChange={() => onToggle(task)}
        className="mt-1"
      />
      <div className="min-w-0 flex-1">
        <label
          htmlFor={checkboxId}
          className={cn("cursor-pointer transition-colors duration-150", done && "text-faint line-through")}
        >
          {task.description}
        </label>
        <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[0.867rem]">
          <span
            className={cn("num transition-colors duration-150", URGENCY_TEXT_CLASS[urgency])}
            title={task.due_date ? formatDate(task.due_date) : undefined}
          >
            {done
              ? task.due_date
                ? `war fällig am ${formatDate(task.due_date)}`
                : "erledigt"
              : dueLabel(task.due_date, today)}
          </span>
          {task.priority !== "mittel" && !done && (
            <span className={task.priority === "hoch" ? "text-ink" : "text-faint"}>
              Priorität {PRIORITY_LABELS[task.priority]}
            </span>
          )}
          {showDocumentLink && task.paperless_doc_id && (
            <Link
              to={`/dokumente/${task.paperless_doc_id}`}

              className="inline-flex items-center gap-1 text-accent underline-offset-4 hover:underline"
            >
              <FileText className="h-3.5 w-3.5" aria-hidden="true" />
              Dokument öffnen
            </Link>
          )}
        </p>
      </div>
      <IconButton label={`Aufgabe „${task.description}“ löschen`} disabled={busy} onClick={() => onDelete(task)}>
        <Trash2 className="h-4 w-4" aria-hidden="true" />
      </IconButton>
    </li>
  );
}

/** Liste mit eingebauter Server-Anbindung für Abhaken und Löschen. */
export function TaskList({
  tasks,
  showDocumentLink,
  intro,
}: {
  tasks: Task[];
  showDocumentLink?: boolean;
  intro: boolean;
}) {
  const update = useUpdateTask();
  const remove = useDeleteTask();
  const failure = update.error ?? remove.error;

  return (
    <>
      {failure && <ErrorState className="mb-3" title="Die Aufgabe konnte nicht geändert werden" error={failure} />}
      <ul className="border-t border-line">
        {tasks.map((task, index) => (
          <TaskRow
            key={task.id}
            intro={{ enabled: intro, index }}
            task={task}
            showDocumentLink={showDocumentLink}
            busy={
              (update.isPending && update.variables.id === task.id) ||
              (remove.isPending && remove.variables === task.id)
            }
            onToggle={(target) =>
              update.mutate({ id: target.id, changes: { status: target.status === "offen" ? "erledigt" : "offen" } })
            }
            onDelete={(target) => remove.mutate(target.id)}
          />
        ))}
      </ul>
    </>
  );
}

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
