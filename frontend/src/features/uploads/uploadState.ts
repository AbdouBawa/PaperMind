/** Fasst Ablage, Lesen und Auswerten eines Uploads zu einem Stand für die Übersicht zusammen. */

import type { Upload } from "./types";

export interface UploadState {
  step: "busy" | "waiting" | "done" | "failed";
  label: string;
  /** Grund bei „waiting“ und „failed“ */
  reason: string | null;
}

type Check = [applies: (upload: Upload) => boolean, step: UploadState["step"], label: string, reason?: keyof Upload];

/** Der erste Treffer zählt: erst Fehler, dann Warten auf einen Dienst, dann die laufende Arbeit. */
const CHECKS: Check[] = [
  [(u) => u.status === "trennung_offen", "waiting", "Trennung prüfen"],
  [(u) => u.status === "getrennt", "done", "in Dokumente getrennt"],
  [(u) => u.status === "ersetzt", "done", "ersetzt"],
  [(u) => u.status === "fehler", "failed", "Fehler", "error_text"],
  [(u) => u.read_status === "fehler", "failed", "nicht gelesen", "read_error"],
  [(u) => u.extract_status === "fehler", "failed", "nicht ausgewertet", "extract_error"],
  [(u) => u.status === "hochgeladen" && u.error_text !== null, "waiting", "wartet auf Paperless", "error_text"],
  [(u) => u.read_status === "wartet" && u.read_error !== null, "waiting", "wartet auf LM Studio", "read_error"],
  [
    (u) => u.extract_status === "wartet" && u.extract_error !== null,
    "waiting",
    "wartet auf LM Studio",
    "extract_error",
  ],
  [(u) => u.read_status === "liest", "busy", "wird gelesen"],
  [(u) => u.read_status === "wartet", "busy", "wartet aufs Lesen"],
  [(u) => u.extract_status === "laeuft" || u.extract_status === "wartet", "busy", "wird ausgewertet"],
  [(u) => u.status === "wird_getrennt", "busy", "wird getrennt"],
  [(u) => u.status !== "fertig", "busy", "wird abgelegt"],
];

export function uploadState(upload: Upload): UploadState {
  const match = CHECKS.find(([applies]) => applies(upload));
  if (!match) return { step: "done", label: "fertig", reason: null };
  const [, step, label, reasonKey] = match;
  const reason = reasonKey ? upload[reasonKey] : null;
  return { step, label, reason: typeof reason === "string" ? reason : null };
}
