/** Datentypen der Backend-API für Personen (siehe docs/api.md). */

export interface PersonRef {
  id: number;
  name: string;
}

export interface Person extends PersonRef {
  documents: number;
}

/** Wem ein Dokument gehört (GET /api/uploads/{id}/person). */
export interface DocumentPerson {
  upload_id: number;
  status: "zugeordnet" | "unklar" | "ohne_angabe";
  /** Alle, denen das Dokument gehört, alphabetisch */
  persons: PersonRef[];
  read_name: string | null;
  /** Nur bei „unklar“: wer gemeint sein könnte */
  candidates: PersonRef[];
  /** IDs der Kandidaten, die sehr wahrscheinlich gemeint sind */
  preselected: number[];
  /** Der Brief geht an mehrere („Familie Mustermann“) */
  several: boolean;
  /** Die Antwort gilt auch für spätere Briefe mit demselben Empfänger */
  remembered: boolean;
  needs_review: boolean;
}

/** Immer alle Personen des Dokuments, `new_name` kommt neu dazu. Beides leer heißt „ohne Person“. */
export interface PersonChoice {
  person_ids: number[];
  new_name?: string;
}
