import { useState } from "react";
import { SectionTitle } from "@/components/ui/basics";
import { Checkbox } from "@/components/ui/checkbox";
import { useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { TaskForm } from "@/features/tasks/components/TaskForm";
import { TaskList } from "@/features/tasks/components/TaskList";
import { useTasks } from "@/features/tasks/queries";

export function TasksSection() {
  const [showDone, setShowDone] = useState(false);
  const tasks = useTasks(showDone ? {} : { status: "offen" });
  // Hier und nicht in der Liste, damit „Erledigte anzeigen“ nicht erneut einblendet
  const intro = useIntroOnce(Boolean(tasks.data && tasks.data.length > 0));

  return (
    <section aria-label="Aufgaben">
      <SectionTitle
        aside={
          <div className="flex items-center gap-2 text-[0.867rem] text-muted">
            <Checkbox id="erledigte" checked={showDone} onCheckedChange={(checked) => setShowDone(checked === true)} />
            <label htmlFor="erledigte" className="cursor-pointer">
              Erledigte anzeigen
            </label>
          </div>
        }
      >
        Aufgaben nach Fälligkeit
      </SectionTitle>

      {tasks.isPending ? (
        <LoadingState label="Aufgaben werden geladen" className="py-6" />
      ) : tasks.isError ? (
        <ErrorState
          title="Die Aufgaben konnten nicht geladen werden"
          error={tasks.error}
          onRetry={() => void tasks.refetch()}
        />
      ) : tasks.data.length === 0 ? (
        <EmptyState title={showDone ? "Noch keine Aufgaben" : "Keine offenen Aufgaben"}>
          Erkannte Fristen aus deinen Dokumenten erscheinen hier von selbst. Eigene Aufgaben legst du unten an.
        </EmptyState>
      ) : (
        <TaskList tasks={tasks.data} intro={intro} />
      )}
      <TaskForm />
    </section>
  );
}
