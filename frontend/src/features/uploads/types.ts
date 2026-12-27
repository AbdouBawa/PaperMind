/** Datentypen der Backend-API für Uploads (siehe docs/api.md). */

export type UploadStatus = "hochgeladen" | "wird_verarbeitet" | "fertig" | "fehler";

export interface Upload {
  id: number;
  filename: string;
  chosen_type: string;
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
}

export type ReadStatus = "wartet" | "liest" | "fertig" | "fehler";

export type ExtractStatus = "laeuft" | "fertig" | "fehler";

/** Noch in Arbeit: Import, Lesen oder Auswerten läuft. */
export const isUploadBusy = (upload: Upload) =>
  upload.status === "wird_verarbeitet" ||
  upload.read_status === "wartet" ||
  upload.read_status === "liest" ||
  upload.extract_status === "laeuft";

export interface UploadConfig {
  max_upload_mb: number;
  allowed_extensions: string[];
}
