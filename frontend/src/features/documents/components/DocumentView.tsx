import { Download, ExternalLink } from "lucide-react";
import type { ReactNode } from "react";
import { useNavigate } from "react-router-dom";
import { TypeSelect } from "@/components/ui/TypeSelect";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { documentDownloadUrl, documentFileUrl } from "@/features/documents/api";
import { useDocumentTypes, useUpdateDocument } from "@/features/documents/queries";
import type { DocumentItem } from "@/features/documents/types";
import { DocumentPlace } from "@/features/boxes/components/DocumentPlace";
import { RecordPanel } from "@/features/records/components/RecordPanel";
import { DocumentPages } from "@/features/splitting/components/DocumentPages";
import { formatDate, formatDateTime } from "@/lib/format";
import { AskButton } from "./AskButton";
import { DocumentTasks } from "./DocumentTasks";
import { TitleEditor } from "./TitleEditor";

export function DocumentView({ document }: { document: DocumentItem }) {
  const types = useDocumentTypes();
  const update = useUpdateDocument(document.id);

  return (
    <>
      <TitleEditor
        title={document.title}
        saving={update.isPending && update.variables.title !== undefined}
        onSave={(title) => update.mutateAsync({ title })}
      />
      {update.isError && (
        <ErrorState className="mb-6" title="Die Änderung wurde nicht gespeichert" error={update.error} />
      )}

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <section aria-label="Vorschau">
          <div className="overflow-hidden border border-line bg-surface">
            {/* Immer iframe: Paperless liefert für Bilder ein Archiv-PDF, das ein <img> nicht zeigt */}
            <iframe
              src={documentFileUrl(document.id)}
              title={`Vorschau von ${document.title}`}
              className="h-[75vh] min-h-96 w-full"
            />
          </div>
          <p className="mt-2 text-[0.867rem] text-muted">
            Wird die Vorschau nicht angezeigt?{" "}
            <a
              href={documentFileUrl(document.id)}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-accent underline underline-offset-4"
            >
              In neuem Tab öffnen
              <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
            </a>
          </p>
        </section>

        <aside aria-label="Angaben">
          {document.upload_id === null ? (
            <PaperlessData document={document} />
          ) : (
            <RecordPanel
              uploadId={document.upload_id}
              typeNames={types.data?.types.map((entry) => entry.name) ?? []}
              fallback={<PaperlessData document={document} />}
            />
          )}
          <dl className="mt-6 border-t border-line">
            {document.upload_id !== null && (
              <MetaRow label="Ablageort">
                <DocumentPlace uploadId={document.upload_id} />
              </MetaRow>
            )}
            <MetaRow label="Hinzugefügt">
              <span className="num">{formatDateTime(document.added)}</span>
            </MetaRow>
            <MetaRow label="Seiten">
              <span className="num">{document.page_count ?? "–"}</span>
            </MetaRow>
            <MetaRow label="Datei">
              <span className="num break-all text-[0.867rem]">{document.original_file_name ?? "–"}</span>
            </MetaRow>
          </dl>

          <DocumentActions document={document} />
        </aside>
      </div>

      <DocumentTasks documentId={document.id} />
    </>
  );
}

function DocumentActions({ document }: { document: DocumentItem }) {
  const navigate = useNavigate();
  return (
    <div className="mt-6 flex flex-col gap-2">
      <Button asChild>
        <a href={documentDownloadUrl(document.id)} download>
          <Download className="h-4 w-4" aria-hidden="true" />
          Original herunterladen
        </a>
      </Button>
      {document.upload_id !== null && (
        // Danach gilt dieses Dokument nicht mehr, die Übersicht zeigt die neuen
        <DocumentPages uploadId={document.upload_id} onReplaced={() => void navigate("/")} />
      )}
      <AskButton uploadId={document.upload_id} />
    </div>
  );
}

/** Ohne Auswertung: nur das, was Paperless selbst weiß. */
function PaperlessData({ document }: { document: DocumentItem }) {
  const types = useDocumentTypes();
  const update = useUpdateDocument(document.id);
  return (
    <>
      {update.isError && <ErrorState title="Die Änderung wurde nicht gespeichert" error={update.error} />}
      <dl className="border-t border-line-strong">
        <MetaRow label="Typ">
          <TypeSelect
            label="Dokumenttyp"
            value={document.document_type}
            options={types.data?.types.map((entry) => entry.name) ?? []}
            disabled={update.isPending || !types.data}
            onChange={(documentType) => {
              if (documentType !== document.document_type) update.mutate({ document_type: documentType });
            }}
          />
        </MetaRow>
        <MetaRow label="Absender">
          {document.correspondent ?? <span className="text-faint">nicht erkannt</span>}
        </MetaRow>
        <MetaRow label="Datum">
          <span className="num">{formatDate(document.created)}</span>
        </MetaRow>
      </dl>
    </>
  );
}

function MetaRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[7.5rem_minmax(0,1fr)] items-center gap-3 border-b border-line py-2.5">
      <dt className="label">{label}</dt>
      <dd className="min-w-0">{children}</dd>
    </div>
  );
}
