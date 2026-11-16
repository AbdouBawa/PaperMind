/**
 * Datenmodell der Prüfansicht (Review).
 *
 * In Meilenstein 1 kommen die Daten aus festen Beispielen (reviewSamples.ts).
 * In Meilenstein 2 liefert das Backend dieselbe Struktur aus der KI-Extraktion.
 * Die Feldnamen `wert`, `konfidenz` und `quelle` stammen aus dem Konzept.
 */

export interface ReviewField {
  key: string;
  label: string;
  /** Erkannter Wert. `null` oder leer heißt: nichts gefunden. */
  wert: string | null;
  /** Sicherheit der Erkennung von 0 bis 1 */
  konfidenz: number;
  /** Woher der Wert stammt, z. B. „Seite 1, Briefkopf“ */
  quelle: string | null;
}

export interface ReviewDeadline {
  key: string;
  beschreibung: string;
  faellig_am: string;
  quelle: string | null;
}

export interface ReviewDocument {
  id: string;
  titel: string;
  dateiname: string;
  /** Zeilen der gezeichneten Beispielseite (statt eines echten Scans) */
  vorschau: string[];
  felder: ReviewField[];
  fristen: ReviewDeadline[];
}

export type Ampel = "gruen" | "gelb" | "rot";

/** Ab dieser Sicherheit gilt ein Feld als sicher erkannt. */
export const SAFE_CONFIDENCE = 0.85;

/** Ampel eines Felds: rot = Wert fehlt, grün = sicher, gelb = unsicher. */
export function ampelFor(field: Pick<ReviewField, "wert" | "konfidenz">): Ampel {
  if (field.wert === null || field.wert.trim() === "") return "rot";
  return field.konfidenz >= SAFE_CONFIDENCE ? "gruen" : "gelb";
}

export const AMPEL_LABEL: Record<Ampel, string> = {
  gruen: "sicher",
  gelb: "unsicher",
  rot: "fehlt",
};

/** Reihenfolge für die Anzeige: fehlende und unsichere Felder zuerst. */
const AMPEL_ORDER: Record<Ampel, number> = { rot: 0, gelb: 1, gruen: 2 };

export function sortByAttention(fields: ReviewField[]): ReviewField[] {
  return [...fields].sort((a, b) => AMPEL_ORDER[ampelFor(a)] - AMPEL_ORDER[ampelFor(b)] || a.konfidenz - b.konfidenz);
}

/** Entscheidung des Nutzers zu einem Feld. */
export type Decision =
  | { art: "offen" }
  | { art: "uebernommen" }
  | { art: "geaendert"; wert: string }
  | { art: "verworfen" };

export const OPEN: Decision = { art: "offen" };

export function formatConfidence(konfidenz: number): string {
  return `${Math.round(konfidenz * 100)} %`;
}
