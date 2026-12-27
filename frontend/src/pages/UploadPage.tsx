/**
 * Hochladen: Dateien auswählen oder hineinziehen, pro Datei den Typ wählen,
 * an das Backend schicken und den Import in Paperless verfolgen.
 */

import { useQueryClient } from "@tanstack/react-query";
import { FilePlus2, Upload as UploadIcon, X } from "lucide-react";
import { type DragEvent, useEffect, useEffectEvent, useMemo, useReducer, useRef, useState } from "react";
import { errorMessage } from "../api/client";
import { getUpload, uploadFile } from "../api/endpoints";
import type { Upload } from "../api/types";
import { ErrorState } from "../components/states";
import { Button, IconButton, PageHeader } from "../components/ui";
import { type UploadItem, UploadRow } from "../components/UploadRow";
import { useDocumentTypes, useUploadConfig } from "../hooks/queries";
import { cn } from "../lib/cn";
import { type PollMeta, keepPolling } from "../lib/polling";
import {
  DEFAULT_ALLOWED_EXTENSIONS,
  DEFAULT_MAX_UPLOAD_MB,
  type RejectedFile,
  allowedLabel,
  checkFiles,
  fileKey,
} from "../lib/fileValidation";

const POLL_INTERVAL_MS = 1500;

type Action =
  | { type: "add"; files: File[]; defaultType: string | null }
  | { type: "remove"; key: string }
  | { type: "set-type"; key: string; documentType: string }
  | { type: "patch"; key: string; changes: Partial<UploadItem> }
  | { type: "clear-finished" };

function reducer(items: UploadItem[], action: Action): UploadItem[] {
  switch (action.type) {
    case "add":
      return [
        ...items,
        ...action.files.map((file) => ({
          key: fileKey(file),
          file,
          documentType: action.defaultType,
          phase: "bereit" as const,
          progress: 0,
        })),
      ];
    case "remove":
      return items.filter((item) => item.key !== action.key);
    case "set-type":
      return items.map((item) => (item.key === action.key ? { ...item, documentType: action.documentType } : item));
    case "patch":
      return items.map((item) => (item.key === action.key ? { ...item, ...action.changes } : item));
    case "clear-finished":
      return items.filter((item) => item.phase !== "fertig");
  }
}

/** Übersetzt den Stand aus dem Backend in die Phase der Zeile. */
function changesFromUpload(upload: Upload): Partial<UploadItem> {
  const read = {
    readStatus: upload.read_status,
    readError: upload.read_error,
    readSeconds: upload.read_seconds,
    extractStatus: upload.extract_status,
    extractError: upload.extract_error,
  };
  if (upload.status === "fertig") return { phase: "fertig", documentId: upload.paperless_doc_id, ...read };
  if (upload.status === "fehler") {
    return { phase: "fehler", error: upload.error_text ?? "Der Import ist fehlgeschlagen." };
  }
  return { phase: "verarbeitung", ...read };
}

/** Solange Paperless importiert oder das Backend noch liest oder auswertet, wird nachgefragt. */
function needsPolling(item: UploadItem): boolean {
  if (item.uploadId === undefined || item.pollStopped) return false;
  if (item.phase === "verarbeitung") return true;
  return (
    item.phase === "fertig" &&
    (item.readStatus === "wartet" || item.readStatus === "liest" || item.extractStatus === "laeuft")
  );
}

export function UploadPage() {
  const [items, dispatch] = useReducer(reducer, []);
  const [rejected, setRejected] = useState<(RejectedFile & { id: number })[]>([]);
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const queryClient = useQueryClient();

  const types = useDocumentTypes();
  const config = useUploadConfig();
  const typeOptions = useMemo(() => types.data?.types.map((entry) => entry.name) ?? [], [types.data]);
  const defaultType = types.data?.default_type ?? null;
  const limits = useMemo(
    () => ({
      allowedExtensions: config.data?.allowed_extensions ?? DEFAULT_ALLOWED_EXTENSIONS,
      maxUploadMb: config.data?.max_upload_mb ?? DEFAULT_MAX_UPLOAD_MB,
    }),
    [config.data],
  );

  // Dateien, die vor dem Laden der Typen hinzukamen, bekommen nachträglich den Standardtyp
  useEffect(() => {
    if (!defaultType) return;
    for (const item of items) {
      if (item.phase === "bereit" && item.documentType === null) {
        dispatch({ type: "set-type", key: item.key, documentType: defaultType });
      }
    }
  }, [defaultType, items]);

  // Stand regelmäßig abfragen, solange Paperless importiert oder das Backend liest
  const processing = items.filter(needsPolling);
  // Zeit seit der letzten Änderung und Fehlversuche je Datei, für die Grenze beim Nachfragen
  const pollMeta = useRef(new Map<string, PollMeta & { stateKey: string }>());
  const processingKey = processing
    .map((item) => `${item.key}:${item.uploadId}:${item.phase}:${item.readStatus}:${item.extractStatus}`)
    .join(",");
  /** Holt den neuen Stand einer Datei und aktualisiert Zeile und veraltete Listen. */
  async function refresh(item: UploadItem, uploadId: number, meta: PollMeta) {
    let upload: Upload;
    try {
      upload = await getUpload(uploadId);
    } catch {
      // Vorübergehender Ausfall: beim nächsten Durchlauf erneut versuchen, aber nicht endlos
      meta.failures += 1;
      return;
    }
    meta.failures = 0;
    const changes = changesFromUpload(upload);
    const imported = changes.phase !== "verarbeitung" && item.phase === "verarbeitung";
    if (imported || changes.readStatus !== item.readStatus || changes.extractStatus !== item.extractStatus) {
      dispatch({ type: "patch", key: item.key, changes });
    }
    // Fertig ausgewertet: die Prüfliste hat jetzt einen Eintrag mehr
    if (changes.extractStatus === "fertig" && item.extractStatus !== "fertig") {
      void queryClient.invalidateQueries({ queryKey: ["review"] });
    }
    if (imported) {
      // Dokumentliste, Kennzahlen und „Zuletzt hochgeladen“ sind jetzt veraltet
      void queryClient.invalidateQueries({ queryKey: ["documents"] });
      void queryClient.invalidateQueries({ queryKey: ["uploads"] });
      void queryClient.invalidateQueries({ queryKey: ["stats"] });
    }
  }

  const poll = useEffectEvent(() => {
    const now = Date.now();
    for (const item of processing) {
      if (item.uploadId === undefined) continue;
      // Neuer Stand (processingKey hat sich geändert): Zeit neu starten
      const stateKey = `${item.phase}:${item.readStatus}:${item.extractStatus}`;
      let meta = pollMeta.current.get(item.key);
      if (meta?.stateKey !== stateKey) {
        meta = { lastChangeAt: now, failures: 0, stateKey };
        pollMeta.current.set(item.key, meta);
      }
      if (keepPolling(meta, now)) void refresh(item, item.uploadId, meta);
      else dispatch({ type: "patch", key: item.key, changes: { pollStopped: true } });
    }
  });
  useEffect(() => {
    if (!processingKey) return;
    const timer = window.setInterval(() => poll(), POLL_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [processingKey]);

  function addFiles(fileList: FileList | File[]) {
    const existing = new Set(items.map((item) => item.key));
    const result = checkFiles(Array.from(fileList), existing, limits);
    if (result.accepted.length > 0) dispatch({ type: "add", files: result.accepted, defaultType });
    setRejected(result.rejected.map((entry, id) => ({ ...entry, id })));
  }

  async function startUpload(item: UploadItem) {
    if (!item.documentType) return;
    dispatch({ type: "patch", key: item.key, changes: { phase: "laedt", progress: 0, error: undefined } });
    try {
      const upload = await uploadFile(item.file, item.documentType, (progress) =>
        dispatch({ type: "patch", key: item.key, changes: { progress } }),
      );
      dispatch({ type: "patch", key: item.key, changes: { uploadId: upload.id, ...changesFromUpload(upload) } });
    } catch (error) {
      dispatch({ type: "patch", key: item.key, changes: { phase: "fehler", error: errorMessage(error) } });
    }
    void queryClient.invalidateQueries({ queryKey: ["uploads"] });
  }

  const ready = items.filter((item) => item.phase === "bereit");
  const typeMissing = ready.some((item) => !item.documentType);
  const finishedCount = items.filter((item) => item.phase === "fertig").length;
  const busy = items.some((item) => item.phase === "laedt");

  function onDrop(event: DragEvent<HTMLDivElement>) {
    event.preventDefault();
    setDragging(false);
    if (event.dataTransfer.files.length > 0) addFiles(event.dataTransfer.files);
  }

  return (
    <>
      <PageHeader
        title="Hochladen"
        description="Dateien auswählen, Typ festlegen, an Paperless übergeben. Der gewählte Typ wird zusätzlich lokal gespeichert."
      />

      {types.isError && (
        <ErrorState
          className="mb-6"
          title="Die Dokumenttypen konnten nicht geladen werden"
          error={types.error}
          onRetry={() => void types.refetch()}
        />
      )}

      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
        className={cn(
          "flex flex-col items-center gap-3 rounded-[10px] border-[1.5px] border-dashed px-6 py-10 text-center transition-[background-color,border-color,transform] duration-300 ease-(--pm-spring)",
          dragging ? "scale-[1.015] border-accent bg-accent-soft" : "border-line-strong bg-surface",
        )}
      >
        <FilePlus2
          className={cn("h-7 w-7", dragging ? "bob text-accent" : "text-faint")}
          strokeWidth={1.5}
          aria-hidden="true"
        />
        <div>
          <p className="font-serif text-[1.25rem] font-medium">Dateien hierher ziehen</p>
          <p className="mt-1 text-[0.933rem] text-muted">
            {allowedLabel(limits.allowedExtensions)} · höchstens <span className="num">{limits.maxUploadMb}</span> MB je
            Datei
          </p>
        </div>
        <Button onClick={() => fileInputRef.current?.click()}>Dateien auswählen</Button>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept={limits.allowedExtensions.join(",")}
          className="sr-only"
          tabIndex={-1}
          aria-label="Dateien auswählen"
          onChange={(event) => {
            if (event.target.files) addFiles(event.target.files);
            // Zurücksetzen, damit dieselbe Datei später erneut gewählt werden kann
            event.target.value = "";
          }}
        />
      </div>

      {rejected.length > 0 && (
        <div role="alert" className="mt-4 rounded-lg border-l-2 border-danger bg-danger-soft px-4 py-3">
          <div className="flex items-start justify-between gap-4">
            <p className="font-medium text-danger">
              {rejected.length === 1
                ? "Eine Datei wurde nicht angenommen"
                : `${rejected.length} Dateien wurden nicht angenommen`}
            </p>
            <IconButton label="Hinweis schließen" className="-mr-2 -mt-1.5" onClick={() => setRejected([])}>
              <X className="h-4 w-4" aria-hidden="true" />
            </IconButton>
          </div>
          <ul className="mt-1 space-y-1 text-[0.933rem]">
            {rejected.map((entry) => (
              <li key={entry.id}>
                <span className="font-medium">{entry.name}</span>
                <span className="text-muted"> · {entry.reason}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {items.length > 0 && (
        <section className="mt-8" aria-label="Ausgewählte Dateien">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line-strong pb-3">
            <p className="label">
              {items.length === 1 ? "1 Datei" : `${items.length} Dateien`}
              {ready.length > 0 && ready.length !== items.length && ` · ${ready.length} bereit`}
            </p>
            <div className="flex flex-wrap items-center gap-2">
              {finishedCount > 0 && (
                <Button variant="ghost" size="sm" onClick={() => dispatch({ type: "clear-finished" })}>
                  Fertige ausblenden
                </Button>
              )}
              <Button
                variant="primary"
                disabled={ready.length === 0 || typeMissing || busy}
                onClick={() => ready.forEach((item) => void startUpload(item))}
              >
                <UploadIcon className="h-4 w-4" aria-hidden="true" />
                Alle hochladen
              </Button>
            </div>
          </div>
          <ul>
            {items.map((item) => (
              <UploadRow
                key={item.key}
                item={item}
                typeOptions={typeOptions}
                onTypeChange={(key, documentType) => dispatch({ type: "set-type", key, documentType })}
                onRemove={(key) => dispatch({ type: "remove", key })}
                onRetry={(key) => {
                  const target = items.find((entry) => entry.key === key);
                  if (target) void startUpload(target);
                }}
              />
            ))}
          </ul>
          {typeMissing && (
            <p className="mt-3 text-[0.867rem] text-danger">
              Mindestens eine Datei hat noch keinen Typ. Ohne Typ wird nicht hochgeladen.
            </p>
          )}
        </section>
      )}

      {items.length === 0 && rejected.length === 0 && (
        <p className="mt-6 text-[0.933rem] text-muted">
          Noch keine Datei ausgewählt. Mehrere Dateien auf einmal sind möglich, jede bekommt ihren eigenen Typ.
        </p>
      )}
    </>
  );
}
