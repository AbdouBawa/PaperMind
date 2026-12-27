import { Link } from "react-router-dom";
import type { ChatTask, ChatTaskList } from "@/features/chat/types";
import { formatDate, todayIso } from "@/lib/format";

/** Aufgaben genau so, wie das Backend sie gefunden hat. */
export function AnswerTasks({ list }: { list: ChatTaskList }) {
  return (
    <div className="mt-4">
      <p className="label mb-1">
        {list.title} ({list.tasks.length})
      </p>
      {list.tasks.length > 0 && (
        <ul className="border-t border-line">
          {list.tasks.map((task) => (
            <li key={task.id} className="border-b border-line py-3">
              <p>{task.description}</p>
              <TaskMeta task={task} />
            </li>
          ))}
        </ul>
      )}
      {list.overdue > 0 && (
        <p className="mt-2 text-[0.867rem] text-danger">
          Dazu {list.overdue === 1 ? "eine überfällige Aufgabe" : `${list.overdue} überfällige Aufgaben`}, siehe{" "}
          <Link to="/" className="underline underline-offset-4">
            Übersicht
          </Link>
        </p>
      )}
    </div>
  );
}

export function TaskMeta({ task }: { task: ChatTask }) {
  const overdue = task.due_date !== null && task.due_date < todayIso();
  return (
    <p className="mt-0.5 flex flex-wrap gap-x-2 text-[0.867rem] text-muted">
      <span className={overdue ? "num text-danger" : "num"}>
        {task.due_date ? `${overdue ? "überfällig seit" : "bis"} ${formatDate(task.due_date)}` : "ohne Frist"}
      </span>
      {task.needs_review && <span className="text-warn">· bitte prüfen</span>}
      {task.document && (
        <span>
          ·{" "}
          {task.document.paperless_doc_id ? (
            <Link
              to={`/dokumente/${task.document.paperless_doc_id}`}
              className="text-accent underline underline-offset-4 hover:text-accent-strong"
            >
              {task.document.title}
            </Link>
          ) : (
            task.document.title
          )}
        </span>
      )}
      {task.document?.place && <span>· {task.document.place}</span>}
    </p>
  );
}
