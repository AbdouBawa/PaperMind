import { FileText } from "lucide-react";
import { Link } from "react-router-dom";
import type { SearchHit } from "@/features/chat/types";

type Passage = Pick<SearchHit, "upload_id" | "text" | "headings" | "pages" | "filename" | "paperless_doc_id">;

interface HitItemProps {
  hit: Passage;
  number?: number;
  /** Ablageort (F02), ohne Angabe steht nichts da */
  place?: string | null;
}

export function HitItem({ hit, number, place }: HitItemProps) {
  const pages = hit.pages.length > 0 ? `Seite ${hit.pages.join(", ")}` : null;
  const title = hit.filename ?? `Upload ${hit.upload_id}`;
  return (
    <li className="border-b border-line py-3">
      <p className="flex min-w-0 flex-wrap items-center gap-x-2 text-[0.867rem]">
        {number !== undefined && <span className="num font-semibold">[{number}]</span>}
        <FileText className="h-3.5 w-3.5 shrink-0 text-faint" aria-hidden="true" />
        {hit.paperless_doc_id ? (
          <Link
            to={`/dokumente/${hit.paperless_doc_id}`}
            className="min-w-0 truncate font-medium text-accent underline underline-offset-4 hover:text-accent-strong"
          >
            {title}
          </Link>
        ) : (
          <span className="min-w-0 truncate font-medium">{title}</span>
        )}
        {pages && <span className="num text-muted">· {pages}</span>}
        {place && <span className="text-muted">· {place}</span>}
      </p>
      {hit.headings.length > 0 && <p className="mt-1 text-[0.867rem] text-muted">{hit.headings.join(" › ")}</p>}
      <p className="mt-1 line-clamp-3 text-[0.933rem] whitespace-pre-line">{hit.text}</p>
    </li>
  );
}
