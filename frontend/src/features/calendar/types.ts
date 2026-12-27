/** Datentypen der Backend-API für Termine (siehe docs/api.md). */

export interface CalendarEvent {
  id: number;
  title: string;
  /** „2027-01-19“ */
  day: string;
  /** „14:30“. `null`: ganztägig */
  start: string | null;
  end: string | null;
  place: string | null;
  note: string | null;
  source: "manuell" | "ki";
  paperless_doc_id: number | null;
  upload_id: number | null;
  needs_review: boolean;
  explanation: string | null;
  created_at: string;
}

export interface EventInput {
  title: string;
  day: string;
  start: string | null;
  end: string | null;
  place: string | null;
  note: string | null;
}

/** Abo-Link ohne Rechnername, den kennt nur der Browser */
export interface CalendarFeed {
  path: string;
}
