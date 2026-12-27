import { FileText } from "lucide-react";
import { useState } from "react";
import { documentThumbUrl } from "@/features/documents/api";
import { cn } from "@/lib/cn";

/** Vorschaubild eines Dokuments. Fällt auf ein Symbol zurück, wenn kein Bild kommt. */
export function Thumb({ documentId, className }: { documentId: number; className?: string }) {
  const [failed, setFailed] = useState(false);
  return (
    <span
      className={cn(
        "flex h-14 w-10 shrink-0 items-center justify-center overflow-hidden rounded-xs border border-line bg-raised",
        className,
      )}
    >
      {failed ? (
        <FileText className="h-4 w-4 text-faint" strokeWidth={1.5} aria-hidden="true" />
      ) : (
        <img
          src={documentThumbUrl(documentId)}
          alt=""
          loading="lazy"
          onError={() => setFailed(true)}
          className="h-full w-full object-cover object-top"
        />
      )}
    </span>
  );
}
