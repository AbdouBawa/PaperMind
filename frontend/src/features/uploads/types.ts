/** Datentypen der Backend-API für Uploads (siehe docs/api.md). */

export type UploadStatus = "hochgeladen" | "wird_verarbeitet" | "fertig" | "fehler" | SplitStatus;

/** Mehrseitige Dateien: wird gelesen und getrennt, wartet auf den Menschen, in Dokumente geteilt, nachträglich ersetzt. */
export type SplitStatus = "wird_getrennt" | "trennung_offen" | "getrennt" | "ersetzt";

export interface Upload {
  id: number;
  filename: string;
  /** Wahl des Menschen. null: Den Typ bestimmt die KI (`ai_type`). */
  chosen_type: string | null;
  ai_type: string | null;
  status: UploadStatus;
  error_text: string | null;
  paperless_task_id: string | null;
  paperless_doc_id: number | null;
  created_at: string;
  /** Lesen und Indexieren für Suche und Chat. null: nie eingereiht (ältere Uploads). */
  read_status: ReadStatus | null;
  read_error: string | null;
  read_pages: number | null;
  read_seconds: number | null;
  /** KI-Auswertung (Typ, Felder, Fristen) nach dem Lesen. null: nie gestartet. */
  extract_status: ExtractStatus | null;
  extract_error: string | null;
  extract_seconds: number | null;
  /** Nur beim Hochladen: Dieselbe Datei gab es schon, das hier ist der frühere Upload. */
  duplicate?: boolean;
}

export type ReadStatus = "wartet" | "liest" | "fertig" | "fehler";

export type ExtractStatus = "wartet" | "laeuft" | "fertig" | "fehler";

/** Noch in Arbeit: Import, Lesen oder Auswerten läuft. */
export const isUploadBusy = (upload: Upload) =>
  upload.status === "hochgeladen" ||
  upload.status === "wird_verarbeitet" ||
  upload.status === "wird_getrennt" ||
  upload.read_status === "wartet" ||
  upload.read_status === "liest" ||
  upload.extract_status === "wartet" ||
  upload.extract_status === "laeuft";

export interface UploadConfig {
  max_upload_mb: number;
  allowed_extensions: string[];
}
