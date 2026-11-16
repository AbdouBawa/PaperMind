/** Fügt CSS-Klassen zusammen und lässt leere Einträge weg. */
export function cn(...parts: Array<string | false | null | undefined>): string {
  return parts.filter(Boolean).join(" ");
}
