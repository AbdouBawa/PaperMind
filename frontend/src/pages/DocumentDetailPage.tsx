/** Detailansicht: links die Vorschau, rechts die Metadaten, darunter die Aufgaben zum Dokument. */

import { ArrowLeft, Check, Download, ExternalLink, MessageSquare, Pencil, X } from "lucide-react";
import { type FormEvent, type ReactNode, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { ApiError } from "../api/client";
import { documentDownloadUrl, documentFileUrl } from "../api/endpoints";
import type { DocumentItem } from "../api/types";
import { useIntroOnce } from "../components/motion";
import { EmptyState, ErrorState, LoadingState } from "../components/states";
import { TaskForm, TaskList } from "../components/tasks";
import { TypeSelect } from "../components/TypeSelect";
import { IconButton, SectionTitle, TextInput, buttonClass } from "../components/ui";
import { useDocument, useDocumentTypes, useTasks, useUpdateDocument } from "../hooks/queries";
import { formatDate, formatDateTime } from "../lib/format";

export function DocumentDetailPage() {
  const id = Number(useParams().id);
  const valid = Number.isInteger(id) && id > 0;
  const document = useDocument(valid ? id : 0);

  const backLink = (
    <Link to="/dokumente" className="mb-5 inline-flex items-center gap-1.5 text-[0.933rem] text-muted hover:text-ink">
      <ArrowLeft className="h-4 w-4" aria-hidden="true" />
      Alle Dokumente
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

function DocumentView({ document }: { document: DocumentItem }) {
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

        <aside aria-label="Metadaten">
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
            <MetaRow label="Absender">{document.correspondent ?? <Missing />}</MetaRow>
            <MetaRow label="Datum">
              <span className="num">{formatDate(document.created)}</span>
            </MetaRow>
            <MetaRow label="Zusammenfassung">
              <span className="text-faint">
                Kommt in Meilenstein 3. Bei neuen Uploads stehen die erkannten Angaben auf der Prüfen-Seite.
              </span>
            </MetaRow>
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

          <div className="mt-6 flex flex-col gap-2">
            <a href={documentDownloadUrl(document.id)} download className={buttonClass("primary")}>
              <Download className="h-4 w-4" aria-hidden="true" />
              Original herunterladen
            </a>
            <Link to="/chat" className={buttonClass("secondary")}>
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
              Im Chat befragen
            </Link>
            <p className="text-[0.8rem] text-faint">Der Chat fragt alle Dokumente, nicht nur dieses.</p>
          </div>
        </aside>
      </div>

      <DocumentTasks documentId={document.id} />
    </>
  );
}

function Missing() {
  return <span className="text-faint">nicht erkannt</span>;
}

function MetaRow({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[7.5rem_minmax(0,1fr)] items-center gap-3 border-b border-line py-2.5">
      <dt className="label">{label}</dt>
      <dd className="min-w-0">{children}</dd>
    </div>
  );
}

interface TitleEditorProps {
  title: string;
  saving: boolean;
  onSave: (title: string) => Promise<unknown>;
}

/** Titel mit Stift-Knopf. Enter speichert, Escape bricht ab. */
function TitleEditor({ title, saving, onSave }: TitleEditorProps) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(title);

  async function submit(event: FormEvent) {
    event.preventDefault();
    const next = draft.trim();
    if (!next || next === title) {
      setEditing(false);
      return;
    }
    try {
      await onSave(next);
      setEditing(false);
    } catch {
      // Die Fehlermeldung zeigt die Seite an, das Feld bleibt zum Korrigieren offen
    }
  }

  if (!editing) {
    return (
      <header className="mb-8 flex items-start gap-2 border-b border-line pb-6">
        <h1 className="min-w-0 break-words font-serif text-[1.75rem] font-medium leading-tight sm:text-[2.125rem]">
          {title}
        </h1>
        <IconButton
          label="Titel ändern"
          className="mt-0.5"
          onClick={() => {
            setDraft(title);
            setEditing(true);
          }}
        >
          <Pencil className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </header>
    );
  }
  return (
    <form onSubmit={(event) => void submit(event)} className="mb-8 flex items-center gap-2 border-b border-line pb-6">
      <TextInput
        autoFocus
        aria-label="Titel"
        value={draft}
        maxLength={128}
        disabled={saving}
        onChange={(event) => setDraft(event.target.value)}
        onKeyDown={(event) => {
          if (event.key === "Escape") setEditing(false);
        }}
        className="h-11 font-serif text-[1.2rem] font-medium"
      />
      <IconButton label="Titel speichern" type="submit" disabled={saving || !draft.trim()} className="text-accent">
        <Check className="h-4 w-4" aria-hidden="true" />
      </IconButton>
      <IconButton label="Abbrechen" disabled={saving} onClick={() => setEditing(false)}>
        <X className="h-4 w-4" aria-hidden="true" />
      </IconButton>
    </form>
  );
}

function DocumentTasks({ documentId }: { documentId: number }) {
  const tasks = useTasks({ doc_id: documentId });
  const intro = useIntroOnce(Boolean(tasks.data && tasks.data.length > 0));
  return (
    <section className="mt-12" aria-label="Aufgaben zu diesem Dokument">
      <SectionTitle>Aufgaben zu diesem Dokument</SectionTitle>
      {tasks.isPending ? (
        <LoadingState label="Aufgaben werden geladen" className="py-4" />
      ) : tasks.isError ? (
        <ErrorState
          title="Die Aufgaben konnten nicht geladen werden"
          error={tasks.error}
          onRetry={() => void tasks.refetch()}
        />
      ) : tasks.data.length === 0 ? (
        <p className="border-y border-line py-4 text-[0.933rem] text-muted">
          Noch keine Aufgabe. Bei neuen Uploads zeigt die Prüfen-Seite erkannte Fristen, Aufgaben entstehen daraus noch
          nicht. Hier von Hand anlegen.
        </p>
      ) : (
        <TaskList tasks={tasks.data} showDocumentLink={false} intro={intro} />
      )}
      <TaskForm documentId={documentId} />
    </section>
  );
}
