/** Ampel und Anzeige einer Angabe. */

import { formatDate } from "@/lib/format";
import type { RecordField } from "./types";

export type Ampel = "gruen" | "gelb" | "rot";

export const AMPEL_LABEL: Record<Ampel, string> = {
  gruen: "sicher",
  gelb: "unsicher",
  rot: "fehlt",
};

/** Was die Zeile zeigt: den geltenden Wert, bei einer offenen Entscheidung den Vorschlag. */
export function shownValue(field: RecordField): string | null {
  return field.open ? (field.proposal ?? field.value) : field.value;
}

/** Rot: nichts da. Gelb: noch zu entscheiden. Grün: gilt. */
export function ampelFor(field: RecordField): Ampel {
  if (!shownValue(field)) return "rot";
  return field.open ? "gelb" : "gruen";
}

/** Fehlendes zuerst, dann Unsicheres. */
export function openFields(fields: RecordField[]): RecordField[] {
  return fields
    .filter((field) => field.open)
    .toSorted((a, b) => Number(Boolean(shownValue(a))) - Number(Boolean(shownValue(b))));
}

/** „Ende Januar“ ist kein Datum, das sich speichern lässt. Das trägt der Mensch selbst ein. */
function isUsable(kind: RecordField["kind"], value: string): boolean {
  if (kind === "date") return /^\d{4}-\d{2}-\d{2}$/.test(value);
  return kind !== "amount" || /^-?\d+(\.\d{1,2})?$/.test(value);
}

/** Vorschläge für „Alles stimmt“. Gilt schon etwas anderes, muss der Mensch zwischen beiden wählen. */
export function acceptable(fields: RecordField[]): Record<string, string> {
  return Object.fromEntries(
    fields.flatMap(({ open, key, kind, proposal, value }) =>
      open && proposal !== null && (value === null || value === proposal) && isUsable(kind, proposal)
        ? [[key, proposal]]
        : [],
    ),
  );
}

const amountFormat = new Intl.NumberFormat("de-DE", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

/** „2027-01-15“ → „15.01.2027“, „1234.56“ → „1.234,56 €“ */
export function formatValue(kind: RecordField["kind"] | undefined, value: string | null): string {
  if (value === null) return "leer";
  if (kind === "date" && /^\d{4}-\d{2}-\d{2}$/.test(value)) return formatDate(value);
  if (kind === "amount" && value !== "" && !Number.isNaN(Number(value)))
    return `${amountFormat.format(Number(value))} €`;
  return value;
}

/** Woher der Wert kommt, in einem Satz unter der Angabe. */
export function originText(field: RecordField): string {
  const place = field.reference ? ` · ${field.reference}` : "";
  if (field.open) return `${field.proposal ? "nicht sicher im Text belegt" : "nichts gefunden"}${place}`;
  if (field.source === "mensch") return "von dir";
  return field.value === null ? "nichts gefunden" : `von der KI${place}`;
}
