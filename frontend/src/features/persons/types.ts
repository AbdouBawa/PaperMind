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
  person: PersonRef | null;
  read_name: string | null;
  /** Nur bei „unklar“: wer gemeint sein könnte */
  candidates: PersonRef[];
  needs_review: boolean;
}

/** Beides leer heißt „ohne Person“. */
export interface PersonChoice {
  person_id?: number | null;
  new_name?: string;
}
