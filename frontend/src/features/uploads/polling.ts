/**
 * Grenzen fürs Nachfragen beim Backend. Ohne sie fragt eine offene Seite endlos, wenn ein Stand hängen bleibt
 * oder das Backend weg ist.
 */

import type { Upload } from "./types";
import { isUploadBusy } from "./types";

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

/** Erneut Gestartetes zählt ab dem Neustart, auch wenn der Upload selbst alt ist. */
const restartedAt = new Map<number, number>();
export const noteRestart = (uploadId: number, now: number) => void restartedAt.set(uploadId, now);

/** Läuft für diesen Upload noch etwas, und ist er jung genug, dass es sich lohnt nachzufragen? */
export function isRecentlyBusy(upload: Upload, now: number): boolean {
  const since = Math.max(Date.parse(upload.created_at), restartedAt.get(upload.id) ?? 0);
  return isUploadBusy(upload) && now - since < BUSY_MAX_AGE_MS;
}
