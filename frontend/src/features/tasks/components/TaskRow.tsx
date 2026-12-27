import { Check, FileText, Pencil, Trash2 } from "lucide-react";
import { useId } from "react";
import { Link } from "react-router-dom";
import { IconButton } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { staggerProps } from "@/components/ui/motion";
import { URGENCY_MARK_CLASS, URGENCY_TEXT_CLASS, dueLabel, dueUrgency } from "@/features/tasks/due";
import type { Task } from "@/features/tasks/types";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";

export interface TaskActions {
  onToggle: (task: Task) => void;
  onEdit: (task: Task) => void;
  /** „Stimmt so“: Die Frist ist geprüft */
  onConfirm: (task: Task) => void;
  onDelete: (task: Task) => void;
}

interface TaskRowProps extends TaskActions {
  task: Task;
  /** Heute, nur für Tests überschreibbar */
  today?: Date;
  /** Verweis auf das Dokument zeigen (auf der Detailseite überflüssig) */
  showDocumentLink?: boolean;
  busy?: boolean;
  /** Position in der Liste, nur für das gestaffelte Einblenden */
  intro?: { enabled: boolean; index: number };
}

export function TaskRow({ task, today, showDocumentLink = true, busy, intro, ...actions }: TaskRowProps) {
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
        onCheckedChange={() => actions.onToggle(task)}
        className="mt-1"
      />
      <div className="min-w-0 flex-1">
        <label
          htmlFor={checkboxId}
          className={cn("cursor-pointer transition-colors duration-150", done && "text-faint line-through")}
        >
          {task.description}
        </label>
        <TaskMeta task={task} today={today} showDocumentLink={showDocumentLink} />
        {task.needs_review && !done && <TaskDoubt task={task} busy={busy} onConfirm={actions.onConfirm} />}
      </div>
      <div className="flex shrink-0">
        <IconButton
          label={`Aufgabe „${task.description}“ bearbeiten`}
          disabled={busy}
          onClick={() => actions.onEdit(task)}
        >
          <Pencil className="h-4 w-4" aria-hidden="true" />
        </IconButton>
        <IconButton
          label={`Aufgabe „${task.description}“ löschen`}
          disabled={busy}
          onClick={() => actions.onDelete(task)}
        >
          <Trash2 className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </div>
    </li>
  );
}

/** Zweite Zeile: Fälligkeit, Priorität und Verweis auf das Dokument. */
function TaskMeta({ task, today, showDocumentLink }: { task: Task; today?: Date; showDocumentLink: boolean }) {
  const done = task.status === "erledigt";
  const doneLabel = task.due_date ? `war fällig am ${formatDate(task.due_date)}` : "erledigt";
  return (
    <p className="mt-0.5 flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[0.867rem]">
      <span
        className={cn(
          "num transition-colors duration-150",
          URGENCY_TEXT_CLASS[dueUrgency(task.due_date, task.status, today)],
        )}
        title={task.due_date ? formatDate(task.due_date) : undefined}
      >
        {done ? doneLabel : dueLabel(task.due_date, today)}
      </span>
      {task.priority !== "mittel" && !done && (
        <span className={task.priority === "hoch" ? "text-ink" : "text-faint"}>Priorität {task.priority}</span>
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
      {task.place && <span className="text-muted">{task.place}</span>}
    </p>
  );
}

/** „Bitte prüfen“ mit dem Grund, bei berechneten Fristen mit dem Rechenweg. */
function TaskDoubt({ task, busy, onConfirm }: { task: Task; busy?: boolean; onConfirm: (task: Task) => void }) {
  return (
    <div className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.867rem]">
      <p className="min-w-0 text-muted">
        <span className="font-medium text-warn">Bitte prüfen</span>
        {task.explanation && <> · {task.explanation}</>}
      </p>
      <Button variant="outline" size="sm" disabled={busy} onClick={() => onConfirm(task)}>
        <Check className="h-4 w-4" aria-hidden="true" />
        Stimmt so
      </Button>
    </div>
  );
}
