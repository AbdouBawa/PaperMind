import { Scissors } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent } from "@/components/ui/dialog";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useMergeDocuments, useStack } from "@/features/splitting/queries";
import type { Stack } from "@/features/splitting/types";
import { StackEditor } from "./StackEditor";

/** Ein abgelegtes Dokument nachträglich teilen oder mit dem nächsten verbinden. */
export function DocumentPages({ uploadId, onReplaced }: { uploadId: number; onReplaced: () => void }) {
  const [open, setOpen] = useState(false);
  return (
    <>
      <Button variant="outline" onClick={() => setOpen(true)}>
        <Scissors className="h-4 w-4" aria-hidden="true" />
        Teilen oder verbinden
      </Button>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent
          title="Dokument teilen oder verbinden"
          description="Dabei entstehen neue Dokumente. Das alte bleibt in Paperless und heißt dort „[ersetzt] …“. Selbst eingetragene Angaben musst du am neuen Dokument noch einmal eintragen."
          className="md:max-w-4xl"
        >
          <PagesBody uploadId={uploadId} onReplaced={onReplaced} />
        </DialogContent>
      </Dialog>
    </>
  );
}

function PagesBody({ uploadId, onReplaced }: { uploadId: number; onReplaced: () => void }) {
  const stack = useStack(uploadId);
  if (stack.isPending) return <LoadingState label="Seiten werden geladen" />;
  if (stack.isError) return <ErrorState error={stack.error} onRetry={() => void stack.refetch()} />;
  return (
    <>
      {stack.data.pages > 1 ? (
        <StackEditor stack={stack.data} needsSplit onDone={onReplaced} />
      ) : (
        <p className="text-muted">Das Dokument hat nur eine Seite, es gibt nichts zu teilen.</p>
      )}
      <MergeWithNext stack={stack.data} onReplaced={onReplaced} />
    </>
  );
}

function MergeWithNext({ stack, onReplaced }: { stack: Stack; onReplaced: () => void }) {
  const merge = useMergeDocuments();
  const nextId = stack.next_id;
  if (nextId === null) return null;
  return (
    <div className="mt-8 border-t border-line pt-5">
      <p className="mb-3">
        Danach kam <span className="num font-medium">{stack.next_filename}</span>. Gehören beide zusammen?
      </p>
      {merge.isError && <ErrorState className="mb-3" title="Nicht verbunden" error={merge.error} />}
      <Button
        variant="outline"
        disabled={merge.isPending}
        onClick={() => merge.mutate({ uploadId: stack.upload_id, withUploadId: nextId }, { onSuccess: onReplaced })}
      >
        {merge.isPending ? "Wird verbunden …" : "Mit dem nächsten verbinden"}
      </Button>
    </div>
  );
}
