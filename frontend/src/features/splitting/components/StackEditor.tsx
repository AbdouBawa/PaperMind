import { type ReactNode, useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { countDocuments, toGroups } from "@/features/splitting/groups";
import { useSplitStack } from "@/features/splitting/queries";
import type { Stack } from "@/features/splitting/types";
import { DocumentGroup } from "./DocumentGroup";

interface StackEditorProps {
  stack: Stack;
  /** Ein abgelegtes Dokument braucht mindestens eine Trennung, ein wartender Stapel darf ein Dokument sein */
  needsSplit?: boolean;
  onDone?: () => void;
  /** Weitere Knöpfe neben dem Abschließen */
  actions?: ReactNode;
}

/** Seiten auf Dokumente verteilen: ein Kasten je Dokument. Beginnt mit dem Vorschlag der KI. */
export function StackEditor({ stack, needsSplit = false, onDone, actions }: StackEditorProps) {
  const split = useSplitStack();
  const [starts, setStarts] = useState<ReadonlySet<number>>(
    () => new Set(stack.starts.filter((start) => start.new).map((start) => start.page)),
  );
  // Der geklickte Knopf wandert mit seiner Seite in einen anderen Kasten und soll den Fokus behalten
  const [moved, setMoved] = useState<number | null>(null);

  function toggle(page: number) {
    const next = new Set(starts);
    if (!next.delete(page)) next.add(page);
    setStarts(next);
    setMoved(page);
  }

  const groups = toGroups(stack.pages, starts);
  const count = countDocuments(stack, groups);
  const unsplit = needsSplit ? "Dokument teilen" : "Als ein Dokument speichern";
  return (
    <>
      <ol className="space-y-4">
        {groups.map((group, index) => (
          <DocumentGroup
            key={group[0]}
            stack={stack}
            number={index + 1}
            pages={group}
            moved={moved}
            onToggle={toggle}
          />
        ))}
      </ol>
      {split.isError && <ErrorState className="mt-4" title="Nicht übernommen" error={split.error} />}
      <div className="mt-6 flex flex-wrap items-center gap-3">
        <Button
          disabled={split.isPending || (needsSplit && count < 2)}
          onClick={() =>
            split.mutate(
              { uploadId: stack.upload_id, starts: [...starts].toSorted((a, b) => a - b) },
              { onSuccess: onDone },
            )
          }
        >
          {split.isPending ? "Wird gespeichert …" : count < 2 ? unsplit : `${count} Dokumente anlegen`}
        </Button>
        {actions}
      </div>
      <p aria-live="polite" className="sr-only">
        {count < 2 ? "Alles ist ein Dokument." : `Es entstehen ${count} Dokumente.`}
      </p>
    </>
  );
}
