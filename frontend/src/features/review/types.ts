/** Datentypen der Backend-API für die Prüfansicht (siehe docs/api.md). */

import type { DocumentPerson } from "@/features/persons/types";
import type { RecordField } from "@/features/records/types";

export interface ReviewDeadline {
  beschreibung: string;
  art: "festes_datum" | "relativ" | "ohne_datum";
  /** ISO-Datum. `null`: Frist ohne Datum oder nicht berechenbar */
  faellig_am: string | null;
  regel: string | null;
  quelle: string | null;
  konfidenz: number;
  /** Wie das Backend eine relative Frist berechnet hat (Richtwert) */
  berechnung: string | null;
}

/** Ein Dokument, bei dem noch etwas zu entscheiden ist (GET /api/review). */
export interface ReviewItem {
  upload_id: number;
  filename: string;
  /** `null`, solange Paperless noch importiert */
  paperless_doc_id: number | null;
  title: string;
  fields: RecordField[];
  person: DocumentPerson | null;
  deadlines: ReviewDeadline[];
  /** Langer Text wurde für das Modell gekürzt */
  truncated: boolean;
  model: string | null;
}
