import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

/** Fügt CSS-Klassen zusammen. Widersprechen sich zwei (z. B. h-11 und h-9), gilt die letzte. */
export function cn(...parts: ClassValue[]): string {
  return twMerge(clsx(parts));
}
