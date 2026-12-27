import { ChevronRight } from "lucide-react";
import { Link } from "react-router-dom";
import { staggerProps } from "@/components/ui/motion";
import type { DocumentItem } from "@/features/documents/types";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";
import { Thumb } from "./Thumb";

export function DocumentListItem({
  document,
  intro,
  index,
  address,
}: {
  document: DocumentItem;
  intro: boolean;
  index: number;
  /** Adresse der Liste, für „Zurück zur Liste“ */
  address: string;
}) {
  return (
    <li className={cn("border-b border-line", intro && "stagger-in")} style={staggerProps(intro, index).style}>
      <Link to={`/dokumente/${document.id}`} state={{ list: address }} className="flex items-center gap-3 py-3">
        <Thumb documentId={document.id} />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{document.title}</span>
          <span className="block truncate text-[0.867rem] text-muted">
            {[document.document_type, document.correspondent, document.persons.join(", ")]
              .filter(Boolean)
              .join(" · ") || "ohne Typ"}
          </span>
          <span className="num block text-[0.8rem] text-faint">{formatDate(document.created)}</span>
        </span>
        <ChevronRight className="h-4 w-4 shrink-0 text-faint" aria-hidden="true" />
      </Link>
    </li>
  );
}
