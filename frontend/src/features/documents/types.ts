/** Datentypen der Backend-API für Dokumente (siehe docs/api.md). */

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
  /** Eintrag im Eingang. `null`: PaperMind hat das Dokument nie gelesen */
  upload_id: number | null;
  /** Namen aller Personen, denen das Dokument gehört */
  persons: string[];
}

/** Gruppe auf der gezeigten Seite, in der Reihenfolge von `results`. */
export interface DocumentGroup {
  /** Typ, Name der Person oder Monat („2026-03“). `null`: ohne Angabe */
  value: string | null;
  /** Über alle Seiten */
  count: number;
  on_page: number;
  /** Hat schon auf einer Seite davor begonnen */
  continued: boolean;
}

export interface Sender {
  name: string;
  documents: number;
}

export interface DocumentPage {
  /** Zeilen über alle Seiten. Nach Person gruppiert steht ein gemeinsames Dokument unter jeder */
  count: number;
  /** Verschiedene Dokumente über alle Seiten */
  documents: number;
  page: number;
  page_size: number;
  results: DocumentItem[];
  /** Leer, wenn nicht gruppiert wird */
  groups: DocumentGroup[];
}

export type DocumentSort = "-created" | "created" | "-added" | "added" | "title" | "-title";

export type DocumentGrouping = "type" | "person" | "month";

export interface DocumentQuery {
  q?: string;
  type?: string;
  person_id?: number;
  without_person?: true;
  sender?: string;
  without_sender?: true;
  date_from?: string;
  date_to?: string;
  sort?: DocumentSort;
  group?: DocumentGrouping;
  page?: number;
  page_size?: number;
}
