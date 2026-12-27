import { useQueryClient } from "@tanstack/react-query";
import { ArrowRight } from "lucide-react";
import { useEffect } from "react";
import { Link } from "react-router-dom";
import { SectionTitle } from "@/components/ui/basics";
import { useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { ScanStatus } from "@/features/scans/components/ScanStatus";
import { SCAN_IDLE_MS, useScans } from "@/features/scans/queries";
import { useUploads } from "@/features/uploads/queries";
import type { Upload } from "@/features/uploads/types";
import { uploadState } from "@/features/uploads/uploadState";
import { cn } from "@/lib/cn";
import { UploadLine } from "./UploadLine";

const SHOWN = 5;

const inProgress = (upload: Upload) => ["busy", "waiting"].includes(uploadState(upload).step);

/** Scan-Ordner, „In Arbeit“ (nur wenn etwas läuft oder wartet) und „Neu angekommen“. */
export function RecentUploads() {
  const queryClient = useQueryClient();
  const scans = useScans();
  const uploads = useUploads(20, scans.data?.enabled ? SCAN_IDLE_MS : false);
  const pending = scans.data?.pending;
  const intro = useIntroOnce(Boolean(uploads.data && uploads.data.length > 0));

  // Eine Datei hat den Scan-Ordner verlassen oder ist neu darin: Die Liste ist veraltet
  useEffect(() => {
    if (pending !== undefined) void queryClient.invalidateQueries({ queryKey: ["uploads"] });
  }, [pending, queryClient]);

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
  const busy = uploads.data.filter(inProgress);
  const arrived = uploads.data.filter((upload) => !inProgress(upload)).slice(0, SHOWN);

  return (
    <>
      {scans.data && <ScanStatus scans={scans.data} />}
      <div className={cn("grid gap-10", busy.length > 0 && "lg:grid-cols-2")}>
        {busy.length > 0 && (
          <section aria-label="In Arbeit">
            <SectionTitle>In Arbeit</SectionTitle>
            <ul className="border-t border-line">
              {busy.map((upload) => (
                <UploadLine key={upload.id} upload={upload} />
              ))}
            </ul>
          </section>
        )}
        <section aria-label="Neu angekommen">
          <SectionTitle aside={<AllDocuments />}>Neu angekommen</SectionTitle>
          {arrived.length === 0 ? (
            <EmptyState title={busy.length > 0 ? "Noch nichts fertig" : "Noch nichts da"}>
              Hochgeladene und gescannte Dateien erscheinen hier mit ihrem Stand.
            </EmptyState>
          ) : (
            <ul className="border-t border-line">
              {arrived.map((upload, index) => (
                <UploadLine key={upload.id} upload={upload} intro={intro} index={index} />
              ))}
            </ul>
          )}
        </section>
      </div>
    </>
  );
}

function AllDocuments() {
  return (
    <Link
      to="/dokumente"
      className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-[0.867rem] text-accent underline-offset-4 hover:underline"
    >
      Alle Dokumente
      <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
    </Link>
  );
}
