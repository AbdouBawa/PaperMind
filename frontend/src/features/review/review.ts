/**
 * Datenmodell der Prüfansicht (Review).
 *
 * Die Daten kommen aus der KI-Extraktion des Backends (GET /api/review).
 * Die Feldnamen `wert`, `konfidenz` und `quelle` stammen aus dem Konzept.
 * `konfidenz` ist eine feste Regel des Backends, keine Wahrscheinlichkeit: 0,95 im gelesenen Text belegt,
 * 0,7 von der KI formuliert oder berechnet, 0,5 nicht belegt, 0 leer.
 */

import type { DocumentPerson } from "@/features/persons/types";
import type { ReviewItem } from "./types";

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
  /** ISO-Datum. `null`: Frist ohne Datum oder nicht berechenbar */
  faellig_am: string | null;
  quelle: string | null;
  /** Regel aus dem Text, z. B. „innerhalb eines Monats nach Bekanntgabe“ */
  regel?: string | null;
  /** Wie das Backend eine relative Frist berechnet hat (Richtwert) */
  berechnung?: string | null;
}

export interface ReviewDocument {
  id: string;
  titel: string;
  dateiname: string;
  /** Dokument in Paperless für die Vorschau, `null` solange Paperless noch importiert */
  paperlessDocId: number | null;
  felder: ReviewField[];
  fristen: ReviewDeadline[];
  person: DocumentPerson | null;
  /** Langer Text wurde für das Modell gekürzt */
  gekuerzt?: boolean;
  modell?: string | null;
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
  return fields.toSorted((a, b) => AMPEL_ORDER[ampelFor(a)] - AMPEL_ORDER[ampelFor(b)] || a.konfidenz - b.konfidenz);
}

/** Entscheidung des Nutzers zu einem Feld. */
export type Decision =
  { art: "offen" } | { art: "uebernommen" } | { art: "geaendert"; wert: string } | { art: "verworfen" };

export const OPEN: Decision = { art: "offen" };

/** Entscheidungen je Dokument und Feld */
export type Decisions = Partial<Record<string, Partial<Record<string, Decision>>>>;

/** Dokumente, bei denen noch mindestens ein Feld oder die Person offen ist. */
export function countPending(queue: ReviewDocument[], decisions: Decisions): number {
  return queue.filter(
    (document) =>
      document.person?.needs_review === true ||
      document.felder.some((field) => (decisions[document.id]?.[field.key] ?? OPEN).art === "offen"),
  ).length;
}

export function formatConfidence(konfidenz: number): string {
  return `${Math.round(konfidenz * 100)} %`;
}

/** Antwort des Backends in das Datenmodell der Prüfansicht übersetzen. */
export function toReviewDocument(item: ReviewItem): ReviewDocument {
  return {
    id: String(item.upload_id),
    titel: item.titel,
    dateiname: item.filename,
    paperlessDocId: item.paperless_doc_id,
    felder: item.felder,
    fristen: item.fristen.map((deadline, index) => ({
      key: `${index}`,
      beschreibung: deadline.beschreibung,
      faellig_am: deadline.faellig_am,
      quelle: deadline.quelle,
      regel: deadline.regel,
      berechnung: deadline.berechnung,
    })),
    person: item.person,
    gekuerzt: item.truncated,
    modell: item.model,
  };
}
