/** Datentypen der Backend-API für die Prüfansicht (siehe docs/api.md). */

import type { DocumentPerson } from "@/features/persons/types";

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
  /** Wem das Dokument gehört. `null` nur, wenn die Zuordnung noch fehlt */
  person: DocumentPerson | null;
  truncated: boolean;
  model: string | null;
}
