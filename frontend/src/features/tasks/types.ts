/** Datentypen der Backend-API für Aufgaben (siehe docs/api.md). */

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
  /** Upload, aus dessen Frist die KI die Aufgabe angelegt hat */
  upload_id: number | null;
  /** „Bitte prüfen“: berechnet, vergangen, ohne Datum oder nicht im Text belegt */
  needs_review: boolean;
  /** Grund dafür, bei berechneten Fristen der Rechenweg */
  explanation: string | null;
  /** Wo das Papier dazu liegt, z. B. „Kiste 2, Blatt 14“ */
  place: string | null;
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
  /** „Stimmt so“ */
  confirmed?: true;
}
