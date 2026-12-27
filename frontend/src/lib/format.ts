/** Anzeigeformate für Größen und Daten, einheitlich für die ganze Oberfläche. */

const dateFormat = new Intl.DateTimeFormat("de-DE", { day: "2-digit", month: "2-digit", year: "numeric" });
const dateTimeFormat = new Intl.DateTimeFormat("de-DE", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
});

/** „Samstag, 14. März 2026“ */
export const DAY_FORMAT = new Intl.DateTimeFormat("de-DE", {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

/** Liest „2026-03-14“ als lokalen Kalendertag (nicht als UTC-Zeitpunkt). */
export function parseDay(value: string): Date {
  const [year, month, day] = value.slice(0, 10).split("-").map(Number);
  return new Date(year, month - 1, day);
}

/** „14.03.2026“ aus einem Tag oder Zeitstempel im ISO-Format. */
export function formatDate(value: string | null | undefined): string {
  const day = !value ? null : value.length <= 10 ? parseDay(value) : new Date(value);
  // Unlesbares kann aus einer von Hand geänderten Adresse kommen
  return day && !Number.isNaN(day.getTime()) ? dateFormat.format(day) : "–";
}

/** „14.03.2026, 09:30“ */
export function formatDateTime(value: string | null | undefined): string {
  if (!value) return "–";
  return dateTimeFormat.format(new Date(value));
}

/** Dateigröße mit deutscher Dezimalschreibweise, z. B. „1,3 MB“. */
export function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  const units = ["KB", "MB", "GB"];
  let value = bytes / 1024;
  let unit = 0;
  while (value >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }
  const digits = value >= 100 ? 0 : 1;
  return `${value.toLocaleString("de-DE", { minimumFractionDigits: digits, maximumFractionDigits: digits })} ${units[unit]}`;
}

/** Ein Tag als „JJJJ-MM-TT“ in Ortszeit, ohne Angabe heute. */
export function todayIso(now: Date = new Date()): string {
  const month = String(now.getMonth() + 1).padStart(2, "0");
  const day = String(now.getDate()).padStart(2, "0");
  return `${now.getFullYear()}-${month}-${day}`;
}
