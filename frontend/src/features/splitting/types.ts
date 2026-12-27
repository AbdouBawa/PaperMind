/** Datentypen der Backend-API fürs Trennen (siehe docs/api.md). */

/** Entscheidung der KI für den Wechsel vor `page`. */
export interface PageStart {
  page: number;
  /** Beginnt hier ein neues Dokument? */
  new: boolean;
  sure: boolean;
  reason: string;
}

export interface Stack {
  upload_id: number;
  filename: string;
  status: string;
  pages: number;
  /** Nummern leerer Seiten, sie gehören zu keinem Dokument */
  blank: number[];
  /** Nur, solange der Stapel wartet. Sonst leer */
  starts: PageStart[];
  /** Das Dokument, das danach kam. Für „Mit dem nächsten verbinden“ */
  next_id: number | null;
  next_filename: string | null;
}
