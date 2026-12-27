import { formatDate, parseDay } from "@/lib/format";

/**
 * Dringlichkeit einer Aufgabe. Dieselbe Regel wie im Backend (/api/stats):
 * „diese Woche“ heißt heute und die sechs folgenden Tage.
 */
export type Urgency = "ueberfaellig" | "diese_woche" | "spaeter" | "ohne_frist" | "erledigt";

const MS_PER_DAY = 24 * 60 * 60 * 1000;
export const WEEK_DAYS = 7;

/** Ganze Tage von heute bis zur Frist. Negativ, wenn die Frist vorbei ist. */
export function daysUntil(dueDate: string, today: Date = new Date()): number {
  const start = new Date(today.getFullYear(), today.getMonth(), today.getDate());
  return Math.round((parseDay(dueDate).getTime() - start.getTime()) / MS_PER_DAY);
}

export function dueUrgency(
  dueDate: string | null,
  status: "offen" | "erledigt" = "offen",
  today: Date = new Date(),
): Urgency {
  if (status === "erledigt") return "erledigt";
  if (!dueDate) return "ohne_frist";
  const days = daysUntil(dueDate, today);
  if (days < 0) return "ueberfaellig";
  if (days < WEEK_DAYS) return "diese_woche";
  return "spaeter";
}

/** Kurzer Text zur Frist, z. B. „heute“, „in 3 Tagen“ oder „seit 2 Tagen überfällig“. */
export function dueLabel(dueDate: string | null, today: Date = new Date()): string {
  if (!dueDate) return "ohne Frist";
  const days = daysUntil(dueDate, today);
  if (days === 0) return "heute";
  if (days === 1) return "morgen";
  if (days === -1) return "seit gestern überfällig";
  if (days < 0) return `seit ${-days} Tagen überfällig`;
  if (days < WEEK_DAYS) return `in ${days} Tagen`;
  return formatDate(dueDate);
}

/** Farbklassen je Dringlichkeit: überfällig rot, diese Woche gelb, sonst neutral. */
export const URGENCY_TEXT_CLASS: Record<Urgency, string> = {
  ueberfaellig: "text-danger",
  diese_woche: "text-warn",
  spaeter: "text-muted",
  ohne_frist: "text-faint",
  erledigt: "text-faint",
};

export const URGENCY_MARK_CLASS: Record<Urgency, string> = {
  ueberfaellig: "bg-danger",
  diese_woche: "bg-warn",
  spaeter: "bg-line-strong",
  ohne_frist: "bg-line",
  erledigt: "bg-line",
};
