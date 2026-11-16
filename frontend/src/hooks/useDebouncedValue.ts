import { useEffect, useState } from "react";

/** Gibt einen Wert erst weiter, wenn er sich eine Weile nicht geändert hat (z. B. Sucheingabe). */
export function useDebouncedValue<T>(value: T, delayMs = 300): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}
