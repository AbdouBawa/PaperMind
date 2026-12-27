/** Detailansicht: links die Vorschau, rechts die Metadaten, darunter die Aufgaben zum Dokument. */

import { ArrowLeft } from "lucide-react";
import { Link, useLocation, useParams } from "react-router-dom";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { DocumentView } from "@/features/documents/components/DocumentView";
import { ApiError } from "@/lib/apiClient";
import { listAddress } from "./listState";
import { useDocument } from "./queries";

export function DocumentDetailPage() {
  const id = Number(useParams().id);
  const valid = Number.isInteger(id) && id > 0;
  const document = useDocument(valid ? id : 0);
  const list = listAddress(useLocation().state);

  const backLink = (
    <Link
      to={list ?? "/dokumente"}
      className="mb-5 inline-flex items-center gap-1.5 text-[0.933rem] text-muted hover:text-ink"
    >
      <ArrowLeft className="h-4 w-4" aria-hidden="true" />
      {list ? "Zurück zur Liste" : "Alle Dokumente"}
    </Link>
  );

  if (!valid || (document.error instanceof ApiError && document.error.status === 404)) {
    return (
      <>
        {backLink}
        <EmptyState title="Dieses Dokument gibt es nicht">Vielleicht wurde es in Paperless gelöscht.</EmptyState>
      </>
    );
  }
  if (document.isPending) {
    return (
      <>
        {backLink}
        <LoadingState label="Dokument wird geladen" />
      </>
    );
  }
  if (document.isError) {
    return (
      <>
        {backLink}
        <ErrorState
          title="Das Dokument konnte nicht geladen werden"
          error={document.error}
          onRetry={() => void document.refetch()}
        />
      </>
    );
  }
  return (
    <>
      {backLink}
      <DocumentView document={document.data} />
    </>
  );
}
