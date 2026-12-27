/** Datentypen der Backend-API für die Prüfansicht (siehe docs/api.md). */

import type { DocumentPerson } from "@/features/persons/types";
import type { RecordField } from "@/features/records/types";

/** Ein Dokument, bei dem noch etwas zu entscheiden ist (GET /api/review). */
export interface ReviewItem {
  upload_id: number;
  filename: string;
  /** `null`, solange Paperless noch importiert */
  paperless_doc_id: number | null;
  title: string;
  fields: RecordField[];
  person: DocumentPerson | null;
  /** Langer Text wurde für das Modell gekürzt */
  truncated: boolean;
  model: string | null;
}
