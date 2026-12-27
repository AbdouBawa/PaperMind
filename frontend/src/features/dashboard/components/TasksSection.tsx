import { useState } from "react";
import { SectionTitle } from "@/components/ui/basics";
import { useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { TaskForm, TaskList } from "@/features/tasks/components/tasks";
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
          <label className="flex cursor-pointer items-center gap-2 text-[0.867rem] text-muted">
            <input
              type="checkbox"
              checked={showDone}
              onChange={(event) => setShowDone(event.target.checked)}
              className="h-3.5 w-3.5 accent-(--pm-accent)"
            />
            Erledigte anzeigen
          </label>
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
          Aufgaben legst du unten von Hand an. Fristen, die die KI erkennt, stehen auf der Prüfen-Seite, Aufgaben
          entstehen daraus noch nicht.
        </EmptyState>
      ) : (
        <TaskList tasks={tasks.data} intro={intro} />
      )}
      <TaskForm />
    </section>
  );
}
