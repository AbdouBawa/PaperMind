import { SectionTitle } from "@/components/ui/basics";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { TaskList } from "@/features/tasks/components/TaskList";
import { useTasks } from "@/features/tasks/queries";

/** Fristen, die die KI im Dokument gefunden hat. Es sind dieselben Aufgaben wie in der Übersicht. */
export function ReviewDeadlines({ uploadId }: { uploadId: number }) {
  const tasks = useTasks({ upload_id: uploadId });
  return (
    <section className="mt-14" aria-label="Erkannte Fristen">
      <SectionTitle>Erkannte Fristen</SectionTitle>
      {tasks.isPending ? (
        <LoadingState label="Fristen werden geladen" className="py-4" />
      ) : tasks.isError ? (
        <ErrorState
          title="Die Fristen konnten nicht geladen werden"
          error={tasks.error}
          onRetry={() => void tasks.refetch()}
        />
      ) : tasks.data.length === 0 ? (
        <p className="border-y border-line py-3 text-muted">Keine Fristen erkannt.</p>
      ) : (
        <TaskList tasks={tasks.data} showDocumentLink={false} intro={false} />
      )}
    </section>
  );
}
