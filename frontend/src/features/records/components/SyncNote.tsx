import { CloudOff, LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useConfirmRecord } from "@/features/records/queries";
import type { DocumentRecord } from "@/features/records/types";

/** Sagt, was von den Angaben schon in Paperless steht und was noch wartet. */
export function SyncNote({ record }: { record: DocumentRecord }) {
  const confirm = useConfirmRecord(record.upload_id);
  const { sync } = record;
  if (sync.protected) {
    return <p className="text-[0.867rem] text-muted">Musterbescheid: Die Angaben gelten nur in PaperMind.</p>;
  }
  if (sync.waiting > 0) {
    return (
      <p role="status" className="flex items-start gap-2 text-[0.867rem] text-warn">
        {sync.error ? (
          <CloudOff className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
        ) : (
          <LoaderCircle className="mt-0.5 h-4 w-4 shrink-0 animate-spin" aria-hidden="true" />
        )}
        {sync.error
          ? `Gespeichert, aber noch nicht in Paperless: ${sync.error} Wird von selbst nachgeholt.`
          : "Gespeichert, wird gerade in Paperless eingetragen."}
      </p>
    );
  }
  const onlyHere = record.fields.some((field) => !field.open && field.value !== null && !field.mirrored);
  if (!onlyHere) return null;
  return (
    <div className="flex flex-wrap items-center gap-3">
      <p className="min-w-48 flex-1 text-[0.867rem] text-muted">
        Angaben der KI stehen bisher nur in PaperMind, nicht in Paperless.
      </p>
      <Button variant="outline" size="sm" disabled={confirm.isPending} onClick={() => confirm.mutate()}>
        Alle so übernehmen
      </Button>
    </div>
  );
}
