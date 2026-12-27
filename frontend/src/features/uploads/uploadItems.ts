/** Stand der ausgewählten Dateien auf der Seite „Hochladen“. */

import { fileKey } from "./fileValidation";
import type { ExtractStatus, ReadStatus, SplitStatus, Upload } from "./types";

/**
 * Phasen einer Datei auf der Upload-Seite:
 * bereit → laedt → verarbeitung → fertig, oder an jeder Stelle → fehler.
 */
export type UploadPhase = "bereit" | "laedt" | "verarbeitung" | "fertig" | "fehler";

export interface UploadItem {
  key: string;
  file: File;
  /** Gewählter Dokumenttyp. null: Den Typ bestimmt die KI. */
  documentType: string | null;
  phase: UploadPhase;
  /** Fortschritt der Übertragung, 0 bis 1 */
  progress: number;
  uploadId?: number;
  documentId?: number | null;
  error?: string;
  /** Nur bei mehreren Seiten: Stand der Trennung in Dokumente */
  split?: SplitStatus | null;
  /** Dieselbe Datei gab es schon, es entsteht kein zweites Dokument */
  duplicate?: boolean;
  /** Paperless ist aus: Die Datei liegt sicher im Eingang und wird später übergeben */
  waitingReason?: string | null;
  /** Lesen für Suche und Chat, läuft nach dem Upload im Backend */
  readStatus?: ReadStatus | null;
  readError?: string | null;
  readSeconds?: number | null;
  /** KI-Auswertung (Typ, Felder, Fristen), läuft nach dem Lesen */
  extractStatus?: ExtractStatus | null;
  extractError?: string | null;
  /** Die Seite hat aufgehört nachzufragen (Stand hängt oder Backend antwortet nicht) */
  pollStopped?: boolean;
}

type Action =
  | { type: "add"; files: File[] }
  | { type: "remove"; key: string }
  | { type: "set-type"; key: string; documentType: string | null }
  | { type: "patch"; key: string; changes: Partial<UploadItem> }
  | { type: "clear-finished" };

export function reducer(items: UploadItem[], action: Action): UploadItem[] {
  switch (action.type) {
    case "add":
      return [
        ...items,
        ...action.files.map((file) => ({
          key: fileKey(file),
          file,
          documentType: null,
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
export function changesFromUpload(upload: Upload): Partial<UploadItem> {
  const read = {
    readStatus: upload.read_status,
    readError: upload.read_error,
    readSeconds: upload.read_seconds,
    extractStatus: upload.extract_status,
    extractError: upload.extract_error,
  };
  if (upload.status === "trennung_offen" || upload.status === "getrennt" || upload.status === "ersetzt") {
    // Gelesen und ausgewertet werden die einzelnen Dokumente
    return { phase: "fertig", split: upload.status, readStatus: null, extractStatus: null };
  }
  const split = upload.status === "wird_getrennt" ? upload.status : null;
  if (upload.status === "fertig") return { phase: "fertig", documentId: upload.paperless_doc_id, split, ...read };
  if (upload.status === "fehler") {
    return { phase: "fehler", error: upload.error_text ?? "Der Import ist fehlgeschlagen." };
  }
  const waitingReason = upload.status === "hochgeladen" ? upload.error_text : null;
  return { phase: "verarbeitung", waitingReason, split, ...read };
}

/** Solange Paperless importiert oder das Backend noch liest oder auswertet, wird nachgefragt. */
export function needsPolling(item: UploadItem): boolean {
  if (item.uploadId === undefined || item.pollStopped) return false;
  if (item.phase === "verarbeitung") return true;
  return (
    item.phase === "fertig" &&
    (item.readStatus === "wartet" ||
      item.readStatus === "liest" ||
      item.extractStatus === "wartet" ||
      item.extractStatus === "laeuft")
  );
}
