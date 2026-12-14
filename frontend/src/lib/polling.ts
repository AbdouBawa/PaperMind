/**
 * Grenzen fürs Nachfragen beim Backend. Ohne sie fragt eine offene Seite endlos, wenn ein Stand hängen bleibt
 * oder das Backend weg ist.
 */

import type { Upload } from "../api/types";
import { isUploadBusy } from "../api/types";

/** So lange darf sich der Stand nicht ändern, bevor die Upload-Seite aufhört. Lesen langer Dokumente dauert Minuten. */
export const POLL_STALL_MS = 15 * 60_000;
/** Fehlgeschlagene Abfragen in Folge, danach Schluss (bei 1,5 s Abstand etwa 30 s ohne Backend). */
export const POLL_MAX_FAILURES = 20;
/** Uploads, die länger als das „beschäftigt“ sind, gelten als hängend und lösen kein Nachfragen mehr aus. */
export const BUSY_MAX_AGE_MS = 60 * 60_000;

export interface PollMeta {
  /** Zeitpunkt der letzten Änderung am Stand (ms) */
  lastChangeAt: number;
  /** Fehlgeschlagene Abfragen in Folge */
  failures: number;
}

/** Soll die Upload-Seite für diese Datei weiter nachfragen? */
export function keepPolling(meta: PollMeta, now: number): boolean {
  return meta.failures < POLL_MAX_FAILURES && now - meta.lastChangeAt < POLL_STALL_MS;
}

/** Läuft für diesen Upload noch etwas, und ist er jung genug, dass es sich lohnt nachzufragen? */
export function isRecentlyBusy(upload: Upload, now: number): boolean {
  return isUploadBusy(upload) && now - Date.parse(upload.created_at) < BUSY_MAX_AGE_MS;
}
