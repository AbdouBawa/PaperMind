import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { SectionTitle } from "@/components/ui/basics";
import { staggerProps, useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { StatusBadge } from "@/features/uploads/components/StatusBadge";
import { useUploads } from "@/features/uploads/queries";
import type { Upload } from "@/features/uploads/types";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";

export function RecentUploads() {
  const uploads = useUploads(5);
  const intro = useIntroOnce(Boolean(uploads.data && uploads.data.length > 0));
  return (
    <section aria-label="Zuletzt hochgeladen">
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
        Zuletzt hochgeladen
      </SectionTitle>
      {uploads.isPending ? (
        <LoadingState label="Uploads werden geladen" className="py-6" />
      ) : uploads.isError ? (
        <ErrorState
          title="Die Uploads konnten nicht geladen werden"
          error={uploads.error}
          onRetry={() => void uploads.refetch()}
        />
      ) : uploads.data.length === 0 ? (
        <EmptyState title="Noch nichts hochgeladen">
          Über PaperMind hochgeladene Dateien erscheinen hier mit ihrem Importstatus.
        </EmptyState>
      ) : (
        <ul className="border-t border-line">
          {uploads.data.map((upload, index) => (
            <RecentUploadRow key={upload.id} upload={upload} intro={intro} index={index} />
          ))}
        </ul>
      )}
    </section>
  );
}

function RecentUploadRow({ upload, intro, index }: { upload: Upload; intro: boolean; index: number }) {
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
        <span>{upload.chosen_type}</span>
        <StatusBadge status={upload.status} />
      </p>
      <p className="num mt-0.5 text-[0.8rem] text-faint">{formatDateTime(upload.created_at)}</p>
      {upload.status === "fehler" && upload.error_text && (
        <p className="mt-1 text-[0.8rem] text-danger">{upload.error_text}</p>
      )}
    </li>
  );
}
