import { ExternalLink } from "lucide-react";
import { documentFileUrl } from "@/features/documents/api";
import type { ReviewItem } from "@/features/review/types";

/** Das echte Dokument aus Paperless (über das eigene Backend), wie in der Detailansicht. */
export function OriginalPreview({ document }: { document: ReviewItem }) {
  if (document.paperless_doc_id === null) {
    return (
      <p className="border border-line bg-surface p-6 text-muted">
        Paperless importiert das Dokument noch. Die Vorschau folgt.
      </p>
    );
  }
  const url = documentFileUrl(document.paperless_doc_id);
  return (
    <figure>
      <div className="overflow-hidden border border-line bg-surface">
        {/* Immer iframe: Paperless liefert für Bilder ein Archiv-PDF, das ein <img> nicht zeigt */}
        <iframe src={url} title={`Vorschau von ${document.title}`} className="h-[70vh] min-h-96 w-full" />
      </div>
      <a
        href={url}
        target="_blank"
        rel="noreferrer"
        className="mt-2 inline-flex min-h-11 items-center gap-1 text-[0.867rem] text-accent underline underline-offset-4"
      >
        In neuem Tab öffnen
        <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
      </a>
    </figure>
  );
}
