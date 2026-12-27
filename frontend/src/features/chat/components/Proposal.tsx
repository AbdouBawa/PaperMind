import { Check } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useCompleteTask } from "@/features/chat/queries";
import type { ChatTask } from "@/features/chat/types";
import { TaskMeta } from "./AnswerTasks";

/** Vorschlag, eine Aufgabe abzuhaken. Erst der Klick auf „Bestätigen“ ändert etwas. */
export function Proposal({ task }: { task: ChatTask }) {
  const complete = useCompleteTask();
  const [rejected, setRejected] = useState(false);
  if (rejected) return null;
  return (
    <section aria-label="Vorschlag" className="mt-4 rounded-[10px] border border-line-strong bg-surface px-4 py-3">
      <p className="label">{complete.isSuccess ? "Erledigt" : "Als erledigt abhaken?"}</p>
      <p className="mt-1">{task.description}</p>
      <TaskMeta task={task} />
      {complete.isError && <ErrorState className="mt-3" title="Nicht abgehakt" error={complete.error} />}
      {complete.isSuccess ? (
        <p role="status" className="mt-2 flex items-center gap-2 text-[0.933rem] text-ok">
          <Check className="h-4 w-4" aria-hidden="true" />
          Abgehakt
        </p>
      ) : (
        <div className="mt-3 flex gap-2">
          <Button size="sm" disabled={complete.isPending} onClick={() => complete.mutate(task.id)}>
            Bestätigen
          </Button>
          <Button size="sm" variant="ghost" disabled={complete.isPending} onClick={() => setRejected(true)}>
            Verwerfen
          </Button>
        </div>
      )}
    </section>
  );
}
