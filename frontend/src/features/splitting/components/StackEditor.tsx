import { useState } from "react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useSplitStack } from "@/features/splitting/queries";
import type { Stack } from "@/features/splitting/types";
import { PageStrip } from "./PageStrip";

interface StackEditorProps {
  stack: Stack;
  /** Ein abgelegtes Dokument braucht mindestens eine Trennung, ein wartender Stapel darf ein Dokument sein */
  needsSplit?: boolean;
  onDone?: () => void;
}

/** Trennungen setzen und übernehmen. Beginnt mit dem Vorschlag der KI. */
export function StackEditor({ stack, needsSplit = false, onDone }: StackEditorProps) {
  const split = useSplitStack();
  const [starts, setStarts] = useState<ReadonlySet<number>>(
    () => new Set(stack.starts.filter((start) => start.new).map((start) => start.page)),
  );

  function toggle(page: number) {
    const next = new Set(starts);
    if (!next.delete(page)) next.add(page);
    setStarts(next);
  }

  const count = starts.size + 1;
  return (
    <>
      <PageStrip stack={stack} starts={starts} onToggle={toggle} />
      {split.isError && <ErrorState className="mt-4" title="Nicht übernommen" error={split.error} />}
      <div className="mt-6 flex flex-wrap items-center gap-4">
        <Button
          disabled={split.isPending || (needsSplit && starts.size === 0)}
          onClick={() =>
            split.mutate(
              { uploadId: stack.upload_id, starts: [...starts].toSorted((a, b) => a - b) },
              { onSuccess: onDone },
            )
          }
        >
          {split.isPending ? "Wird übernommen …" : "Übernehmen"}
        </Button>
        <p aria-live="polite" className="text-[0.933rem] text-muted">
          {count === 1 ? "Alles ist ein Dokument." : `Es entstehen ${count} Dokumente.`}
        </p>
      </div>
    </>
  );
}
