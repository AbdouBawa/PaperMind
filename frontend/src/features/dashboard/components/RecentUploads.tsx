import { ArrowRight, LoaderCircle } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { SectionTitle } from "@/components/ui/basics";
import { staggerProps, useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StatusBadge } from "@/features/uploads/components/StatusBadge";
import { isRecentlyBusy } from "@/features/uploads/polling";
import { useUploads } from "@/features/uploads/queries";
import type { Upload } from "@/features/uploads/types";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";

const SHOWN = 5;

/** Woran gerade gearbeitet wird, in der Reihenfolge der Schritte im Backend. */
function busyLabel(upload: Upload): string {
  if (upload.status === "wird_verarbeitet") return "wird abgelegt";
  if (upload.read_status === "wartet") return "wartet aufs Lesen";
  if (upload.read_status === "liest") return "wird gelesen";
  return "wird ausgewertet";
}

/** „Wird gerade gelesen“ (nur wenn etwas läuft) und „Neu angekommen“. */
export function RecentUploads() {
  const uploads = useUploads(20);
  const intro = useIntroOnce(Boolean(uploads.data && uploads.data.length > 0));
  if (uploads.isPending) return <LoadingState label="Uploads werden geladen" className="py-6" />;
  if (uploads.isError) {
    return (
      <ErrorState
        title="Die Uploads konnten nicht geladen werden"
        error={uploads.error}
        onRetry={() => void uploads.refetch()}
      />
    );
  }
  const isBusy = (upload: Upload) => isRecentlyBusy(upload, uploads.dataUpdatedAt);
  const busy = uploads.data.filter(isBusy);
  const arrived = uploads.data.filter((upload) => !isBusy(upload)).slice(0, SHOWN);

  return (
    <div className={cn("grid gap-10", busy.length > 0 && "lg:grid-cols-2")}>
      {busy.length > 0 && (
        <section aria-label="Wird gerade gelesen">
          <SectionTitle>Wird gerade gelesen</SectionTitle>
          <ul className="border-t border-line">
            {busy.map((upload) => (
              <UploadLine key={upload.id} upload={upload}>
                <span className="inline-flex items-center gap-1.5 font-medium text-warn">
                  <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                  {busyLabel(upload)}
                </span>
              </UploadLine>
            ))}
          </ul>
        </section>
      )}
      <section aria-label="Neu angekommen">
        <SectionTitle
          aside={
            <Link
              to="/dokumente"
              className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-[0.867rem] text-accent underline-offset-4 hover:underline"
            >
              Alle Dokumente
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          }
        >
          Neu angekommen
        </SectionTitle>
        {arrived.length === 0 ? (
          <EmptyState title={busy.length > 0 ? "Noch nichts fertig" : "Noch nichts hochgeladen"}>
            Über PaperMind hochgeladene Dateien erscheinen hier mit ihrem Importstatus.
          </EmptyState>
        ) : (
          <ul className="border-t border-line">
            {arrived.map((upload, index) => (
              <UploadLine key={upload.id} upload={upload} intro={intro} index={index}>
                <StatusBadge status={upload.status} />
              </UploadLine>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

interface UploadLineProps {
  upload: Upload;
  /** Stand des Uploads, rechts in der Zeile */
  children: ReactNode;
  intro?: boolean;
  index?: number;
}

function UploadLine({ upload, children, intro = false, index = 0 }: UploadLineProps) {
  const name = <span className="block truncate font-medium">{upload.filename}</span>;
  return (
    <li {...staggerProps(intro, index)} className={cn("border-b border-line py-3", intro && "stagger-in")}>
      {upload.paperless_doc_id ? (
        <Link to={`/dokumente/${upload.paperless_doc_id}`} className="hover:text-accent">
          {name}
        </Link>
      ) : (
        name
      )}
      <p className="mt-0.5 flex flex-wrap items-center justify-between gap-x-3 text-[0.867rem] text-muted">
        <span>
          {upload.chosen_type} · <span className="num">{formatDateTime(upload.created_at)}</span>
        </span>
        {children}
      </p>
      {upload.status === "fehler" && upload.error_text && (
        <p className="mt-1 text-[0.8rem] text-danger">{upload.error_text}</p>
      )}
    </li>
  );
}
