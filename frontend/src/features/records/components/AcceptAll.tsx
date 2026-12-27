import { CheckCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { acceptable, openFields } from "@/features/records/fields";
import { useAcceptProposals } from "@/features/records/queries";
import type { RecordField } from "@/features/records/types";

/** Übernimmt alle Vorschläge mit einem Klick. Bei einem einzigen genügt der Knopf an der Angabe. */
export function AcceptAll({ uploadId, fields }: { uploadId: number; fields: RecordField[] }) {
  const accept = useAcceptProposals(uploadId);
  const values = acceptable(fields);
  const count = Object.keys(values).length;
  if (count < 2) return null;
  const rest = openFields(fields).length - count;
  return (
    <div className="mb-4">
      <Button disabled={accept.isPending} onClick={() => accept.mutate(values)}>
        <CheckCheck className="h-4 w-4" aria-hidden="true" />
        Alles stimmt
      </Button>
      <p className="mt-1.5 text-[0.867rem] text-muted">
        Übernimmt {count} Vorschläge.
        {rest > 0 && ` ${rest === 1 ? "1 Angabe bleibt" : `${rest} Angaben bleiben`} offen, dort musst du entscheiden.`}
      </p>
      {accept.isError && <ErrorState className="mt-2" title="Nicht gespeichert" error={accept.error} />}
    </div>
  );
}
