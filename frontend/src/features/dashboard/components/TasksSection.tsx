import { useState } from "react";
import { SectionTitle } from "@/components/ui/basics";
import { Checkbox } from "@/components/ui/checkbox";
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
