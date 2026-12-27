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

export interface ModelEntry {
  name: string;
  loaded: boolean;
}

export interface ModelChoice {
  current: string;
  available: ModelEntry[];
}

/** Ein Dokument, wie der Chat es nennt. */
export interface ChatDocument {
  upload_id: number;
  title: string;
  filename: string;
  paperless_doc_id: number | null;
  /** Ablageort (F02), `null`: keiner bekannt */
  place: string | null;
}

export interface ChatSource {
  /** Nummer, mit der die Antwort die Stelle nennt, z. B. [2] */
  n: number;
  document: ChatDocument;
  text: string;
  headings: string[];
  pages: number[];
}

export interface ChatTask {
  id: number;
  description: string;
  due_date: string | null;
  needs_review: boolean;
  document: ChatDocument | null;
}

export interface ChatTaskList {
  title: string;
  tasks: ChatTask[];
  /** Überfällige Aufgaben, die nicht in der Liste stehen */
  overdue: number;
}

/** Ereignisse aus `POST /api/chat/stream`, eines je Zeile */
export type ChatEvent =
  | { type: "step"; label: string }
  | { type: "text"; text: string }
  | { type: "sources"; sources: ChatSource[] }
  | ({ type: "tasks" } & ChatTaskList)
  | { type: "proposal"; task: ChatTask }
  | { type: "done"; model: string; cited: number[] }
  | { type: "error"; detail: string; code: string };

export interface ChatMessage {
  role: "user" | "assistant";
  text: string;
}

export interface ChatRequest {
  question: string;
  history: ChatMessage[];
  upload_id: number | null;
}
