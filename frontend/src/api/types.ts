/** Datentypen der Backend-API (siehe docs/api.md). */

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

export interface SearchHit {
  chunk_id: number;
  upload_id: number;
  text: string;
  headings: string[];
  pages: number[];
  is_contact: boolean;
  score: number;
  filename: string | null;
  paperless_doc_id: number | null;
}

export interface SearchResult {
  query: string;
  hits: SearchHit[];
}

export interface ChatSource extends SearchHit {
  /** Nummer, mit der die Antwort den Abschnitt nennt, z. B. [2] */
  n: number;
  cited: boolean;
}

export interface ModelEntry {
  name: string;
  loaded: boolean;
}

export interface ModelChoice {
  current: string;
  available: ModelEntry[];
}

export interface ChatAnswer {
  question: string;
  answer: string;
  model: string;
  sources: ChatSource[];
}

export interface UploadConfig {
  max_upload_mb: number;
  allowed_extensions: string[];
}

export interface DocumentType {
  name: string;
  paperless_id: number | null;
}

export interface DocumentTypeList {
  default_type: string;
  types: DocumentType[];
}

export interface DocumentItem {
  id: number;
  title: string;
  document_type: string | null;
  document_type_id: number | null;
  correspondent: string | null;
  created: string | null;
  added: string | null;
  mime_type: string | null;
  page_count: number | null;
  original_file_name: string | null;
}

export interface DocumentPage {
  count: number;
  page: number;
  page_size: number;
  results: DocumentItem[];
}

export type DocumentSort = "-created" | "created" | "-added" | "added" | "title" | "-title";

export interface DocumentQuery {
  q?: string;
  type?: string;
  date_from?: string;
  date_to?: string;
  sort?: DocumentSort;
  page?: number;
  page_size?: number;
}

export type TaskPriority = "niedrig" | "mittel" | "hoch";
export type TaskStatus = "offen" | "erledigt";

export interface Task {
  id: number;
  paperless_doc_id: number | null;
  description: string;
  due_date: string | null;
  priority: TaskPriority;
  status: TaskStatus;
  source: "manuell" | "ki";
  created_at: string;
}

export interface TaskInput {
  description: string;
  due_date?: string | null;
  priority?: TaskPriority;
  paperless_doc_id?: number | null;
}

export interface TaskChanges {
  description?: string;
  due_date?: string | null;
  priority?: TaskPriority;
  status?: TaskStatus;
}

export interface Stats {
  documents_total: number | null;
  uploads_last_7_days: number;
  tasks_open: number;
  tasks_overdue: number;
  tasks_due_this_week: number;
  tasks_done: number;
}

export interface Health {
  status: string;
  paperless: { reachable: boolean; version: string | null; detail: string | null };
}

/** Ein von der KI ausgewertetes Dokument für die Prüfansicht (GET /api/review). */
export interface ReviewItem {
  upload_id: number;
  filename: string;
  paperless_doc_id: number | null;
  chosen_type: string;
  ai_type: string | null;
  type_matches: boolean | null;
  titel: string;
  felder: { key: string; label: string; wert: string | null; konfidenz: number; quelle: string | null }[];
  fristen: {
    beschreibung: string;
    art: "festes_datum" | "relativ" | "ohne_datum";
    faellig_am: string | null;
    regel: string | null;
    quelle: string | null;
    konfidenz: number;
    berechnung: string | null;
  }[];
  truncated: boolean;
  model: string | null;
}
