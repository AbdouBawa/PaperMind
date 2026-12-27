import { SectionTitle } from "@/components/ui/basics";
import { useIntroOnce } from "@/components/ui/motion";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { TaskForm } from "@/features/tasks/components/TaskForm";
import { TaskList } from "@/features/tasks/components/TaskList";
import { useTasks } from "@/features/tasks/queries";

export function DocumentTasks({ documentId }: { documentId: number }) {
  const tasks = useTasks({ doc_id: documentId });
  const intro = useIntroOnce(Boolean(tasks.data && tasks.data.length > 0));
  return (
    <section className="mt-12" aria-label="Aufgaben zu diesem Dokument">
      <SectionTitle>Aufgaben zu diesem Dokument</SectionTitle>
      {tasks.isPending ? (
        <LoadingState label="Aufgaben werden geladen" className="py-4" />
      ) : tasks.isError ? (
        <ErrorState
          title="Die Aufgaben konnten nicht geladen werden"
          error={tasks.error}
          onRetry={() => void tasks.refetch()}
        />
      ) : tasks.data.length === 0 ? (
        <p className="border-y border-line py-4 text-[0.933rem] text-muted">
          Keine Aufgabe. Erkannte Fristen erscheinen hier von selbst, eigene Aufgaben legst du unten an.
        </p>
      ) : (
        <TaskList tasks={tasks.data} showDocumentLink={false} intro={intro} />
      )}
      <TaskForm documentId={documentId} />
    </section>
  );
}
