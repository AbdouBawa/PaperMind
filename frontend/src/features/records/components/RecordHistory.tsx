import { Undo2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { formatValue } from "@/features/records/fields";
import { useUndoChange } from "@/features/records/queries";
import type { DocumentRecord, RecordChange } from "@/features/records/types";
import { formatDateTime } from "@/lib/format";

/** Verlauf: wer was wann geändert hat, eingeklappt. */
export function RecordHistory({ record }: { record: DocumentRecord }) {
  const undo = useUndoChange();
  if (record.history.length === 0) return null;
  const kinds = new Map(record.fields.map((field) => [field.key, field.kind]));
  return (
    <details className="mt-4">
      <summary className="flex min-h-11 cursor-pointer items-center font-medium">
        Verlauf <span className="num ml-1.5 text-muted">({record.history.length})</span>
      </summary>
      {undo.isError && <ErrorState className="mb-3" title="Nicht zurückgenommen" error={undo.error} />}
      <ol className="border-t border-line">
        {record.history.map((change) => (
          <ChangeRow
            key={change.id}
            change={change}
            text={(value) => formatValue(kinds.get(change.key), value)}
            busy={undo.isPending}
            onUndo={() => undo.mutate(change.id)}
          />
        ))}
      </ol>
    </details>
  );
}

interface ChangeRowProps {
  change: RecordChange;
  text: (value: string | null) => string;
  busy: boolean;
  onUndo: () => void;
}

function ChangeRow({ change, text, busy, onUndo }: ChangeRowProps) {
  return (
    <li className="flex items-start justify-between gap-2 border-b border-line py-2 text-[0.9rem]">
      <div className="min-w-0">
        <p className="break-words">
          {change.label}: <span className="text-muted">{text(change.old_value)}</span> → {text(change.new_value)}
        </p>
        <p className="num text-[0.8rem] text-faint">
          {change.source === "ki" ? "KI" : "du"}, {formatDateTime(change.changed_at)}
        </p>
      </div>
      {change.can_undo && (
        <Button size="sm" variant="ghost" disabled={busy} onClick={onUndo} aria-label={`${change.label} zurücknehmen`}>
          <Undo2 className="h-3.5 w-3.5" aria-hidden="true" />
          Zurücknehmen
        </Button>
      )}
    </li>
  );
}
