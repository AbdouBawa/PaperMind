import { FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useChatDocument } from "@/features/chat/queries";

/** Zeigt, dass der Chat nur ein Dokument befragt, und hebt die Beschränkung auf. */
export function ScopeBar({ uploadId, onClear }: { uploadId: number; onClear: () => void }) {
  const document = useChatDocument(uploadId);
  return (
    <div className="mb-5 max-w-3xl">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-[10px] border border-line-strong bg-surface px-4 py-2">
        <FileText className="h-4 w-4 shrink-0 text-faint" aria-hidden="true" />
        <p className="min-w-0 flex-1 break-words text-[0.933rem]">
          Fragt nur dieses Dokument: <strong>{document.data?.title ?? `Nr. ${uploadId}`}</strong>
        </p>
        <Button size="sm" variant="ghost" onClick={onClear}>
          Alle Dokumente fragen
        </Button>
      </div>
      {document.isError && <ErrorState className="mt-3" title="Dokument nicht gefunden" error={document.error} />}
    </div>
  );
}
