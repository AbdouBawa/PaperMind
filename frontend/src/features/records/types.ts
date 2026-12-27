/** Datentypen der Backend-API für die Angaben eines Dokuments (siehe docs/api.md). */

import type { DocumentPerson } from "@/features/persons/types";

export type ChangeSource = "ki" | "mensch";

/** Eine Angabe: `value` gilt, `proposal` schlägt die KI vor. `open`: Der Mensch muss noch entscheiden. */
export interface RecordField {
  key: string;
  label: string;
  kind: "text" | "date" | "amount" | "worded" | "type";
  value: string | null;
  proposal: string | null;
  /** Feste Regel, keine Wahrscheinlichkeit: 0,95 im Text belegt, 0,7 von der KI formuliert, 0,5 nicht belegt, 0 leer */
  confidence: number;
  reference: string | null;
  source: ChangeSource;
  open: boolean;
  mirrored: boolean;
}

export interface RecordChange {
  id: number;
  key: string;
  label: string;
  old_value: string | null;
  new_value: string | null;
  source: ChangeSource;
  changed_at: string;
  can_undo: boolean;
}

export interface PaperlessSyncState {
  automatic: boolean;
  /** Musterbescheid: Angaben gelten nur in PaperMind */
  protected: boolean;
  waiting: number;
  error: string | null;
}

export interface DocumentRecord {
  upload_id: number;
  fields: RecordField[];
  person: DocumentPerson | null;
  needs_review: boolean;
  history: RecordChange[];
  sync: PaperlessSyncState;
}
