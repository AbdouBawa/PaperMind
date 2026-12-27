/**
 * Prüfung der ausgewählten Dateien schon im Browser.
 * Das Backend prüft dieselben Regeln noch einmal. Hier geht es nur darum,
 * dem Nutzer sofort eine klare Meldung zu geben.
 */

import { formatBytes } from "@/lib/format";

export const DEFAULT_ALLOWED_EXTENSIONS = [".pdf", ".png", ".jpg", ".jpeg", ".tif", ".tiff"];
export const DEFAULT_MAX_UPLOAD_MB = 50;

export interface UploadLimits {
  allowedExtensions: string[];
  maxUploadMb: number;
}

export interface RejectedFile {
  name: string;
  reason: string;
}

export interface FileCheckResult {
  accepted: File[];
  rejected: RejectedFile[];
}

/** Erkennungsmerkmal einer Datei, um doppelte Auswahl zu bemerken. */
export function fileKey(file: File): string {
  return `${file.name}|${file.size}|${file.lastModified}`;
}

export function fileExtension(name: string): string {
  const dot = name.lastIndexOf(".");
  return dot > 0 ? name.slice(dot).toLowerCase() : "";
}

/** Erlaubte Formate als Text, z. B. „PDF, PNG, JPG, JPEG, TIF, TIFF“. */
export function allowedLabel(extensions: string[]): string {
  return extensions.map((extension) => extension.slice(1).toUpperCase()).join(", ");
}

/**
 * Teilt neu gewählte Dateien in angenommene und abgelehnte auf.
 * `existingKeys` sind die Dateien, die schon in der Liste stehen.
 */
export function checkFiles(files: File[], existingKeys: Set<string>, limits: UploadLimits): FileCheckResult {
  const accepted: File[] = [];
  const rejected: RejectedFile[] = [];
  const seen = new Set(existingKeys);
  const maxBytes = limits.maxUploadMb * 1024 * 1024;

  for (const file of files) {
    const extension = fileExtension(file.name);
    if (!limits.allowedExtensions.includes(extension)) {
      const shown = extension || "ohne Endung";
      rejected.push({
        name: file.name,
        reason: `Format nicht unterstützt (${shown}). Erlaubt: ${allowedLabel(limits.allowedExtensions)}.`,
      });
    } else if (file.size === 0) {
      rejected.push({ name: file.name, reason: "Die Datei ist leer." });
    } else if (file.size > maxBytes) {
      rejected.push({
        name: file.name,
        reason: `Zu groß (${formatBytes(file.size)}). Erlaubt sind höchstens ${limits.maxUploadMb} MB.`,
      });
    } else if (seen.has(fileKey(file))) {
      rejected.push({ name: file.name, reason: "Diese Datei ist schon ausgewählt." });
    } else {
      seen.add(fileKey(file));
      accepted.push(file);
    }
  }
  return { accepted, rejected };
}
