/** Datentypen der Backend-API für Kisten und Ablageort (siehe docs/api.md). */

export interface Box {
  number: number;
  /** Bekommt die Blätter aller neuen Dokumente. Höchstens eine Kiste ist aktiv */
  active: boolean;
  /** Zuletzt vergebenes Blatt, 0 = noch leer */
  last_sheet: number;
  /** So viele Dokumente haben ihren Ablageort in dieser Kiste */
  documents: number;
}

/** Wo das Papier eines Dokuments liegt. ``text`` leer: kein Ablageort */
export interface Place {
  text: string | null;
  box: number | null;
  first_sheet: number | null;
  last_sheet: number | null;
}

/** ``box: null`` entfernt den Ablageort. */
export interface PlaceInput {
  box: number | null;
  first_sheet?: number;
  last_sheet?: number;
}
