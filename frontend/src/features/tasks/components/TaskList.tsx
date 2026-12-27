import { useState } from "react";
import { ErrorState } from "@/components/ui/states";
import { useDeleteTask, useUpdateTask } from "@/features/tasks/queries";
import type { Task } from "@/features/tasks/types";
import { TaskEditDialog } from "./TaskEditDialog";
import { TaskRow } from "./TaskRow";

interface TaskListProps {
  tasks: Task[];
  showDocumentLink?: boolean;
  intro: boolean;
}

/** Liste mit eingebauter Server-Anbindung für Abhaken, Bearbeiten und Löschen. */
export function TaskList({ tasks, showDocumentLink, intro }: TaskListProps) {
  const update = useUpdateTask();
  const remove = useDeleteTask();
  const [editing, setEditing] = useState<Task | null>(null);
  const failure = update.error ?? remove.error;
  const isBusy = (id: number) =>
    (update.isPending && update.variables.id === id) || (remove.isPending && remove.variables === id);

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
            busy={isBusy(task.id)}
            onToggle={({ id, status }) =>
              update.mutate({ id, changes: { status: status === "offen" ? "erledigt" : "offen" } })
            }
            onConfirm={({ id }) => update.mutate({ id, changes: { confirmed: true } })}
            onEdit={setEditing}
            onDelete={({ id }) => remove.mutate(id)}
          />
        ))}
      </ul>
      {editing && <TaskEditDialog key={editing.id} task={editing} onClose={() => setEditing(null)} />}
    </>
  );
}
