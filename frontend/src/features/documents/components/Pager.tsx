import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button } from "@/components/ui/button";
import type { DocumentPage } from "@/features/documents/types";

export function Pager({ data, onPage }: { data: DocumentPage; onPage: (page: number) => void }) {
  const { count, documents, page, page_size: size } = data;
  const pageCount = Math.max(1, Math.ceil(count / size));
  const first = count > 0 ? (page - 1) * size + 1 : 0;
  return (
    <nav aria-label="Seiten" className="mt-5 flex items-center justify-between gap-4">
      <p className="num text-[0.867rem] text-muted">
        {first}–{Math.min(page * size, count)} von {count}
        {/* Ein Brief an mehrere steht unter jeder Person */}
        {documents < count && (
          <span className="block">
            {documents === 1 ? "1 verschiedenes Dokument" : `${documents} verschiedene Dokumente`}
          </span>
        )}
      </p>
      <div className="flex items-center gap-2">
        <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => onPage(page - 1)}>
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          Zurück
        </Button>
        <span className="num px-1 text-[0.867rem] text-muted">
          {page} / {pageCount}
        </span>
        <Button variant="outline" size="sm" disabled={page >= pageCount} onClick={() => onPage(page + 1)}>
          Weiter
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </nav>
  );
}
