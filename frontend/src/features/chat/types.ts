/** Datentypen der Backend-API für Chat, Suche und Modelle (siehe docs/api.md). */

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
