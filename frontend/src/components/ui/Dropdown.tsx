/**
 * Auswahl aus einer kurzen Liste (Filter, Sortierung, Priorität): Select von shadcn/ui mit fertiger Beschriftung.
 */

import { cn } from "@/lib/cn";
import { Select, SelectContent, SelectItem, SelectTrigger } from "./select";

export interface DropdownOption<T extends string = string> {
  value: T;
  label: string;
}

interface DropdownProps<T extends string> {
  /** Wird mit `<label htmlFor={id}>` verknüpft. */
  id: string;
  value: T;
  options: DropdownOption<T>[];
  onChange: (value: T) => void;
  /** Beschriftung für Screenreader, z. B. „Typ“. Der gewählte Wert wird angehängt. */
  label: string;
  disabled?: boolean;
  className?: string;
  /** Schlicht und schmal für Kopfzeilen (Monat und Jahr im Kalender): ohne Rahmen, Serifenschrift */
  compact?: boolean;
}

const COMPACT =
  "w-auto gap-1 border-0 bg-transparent px-2 font-serif text-[1.0625rem] font-medium hover:bg-raised data-[state=open]:bg-raised md:h-9";

// Radix erlaubt keinen leeren Wert („Alle Typen“), darum wird er unterwegs ersetzt
const EMPTY = "__leer__";
const toInner = (value: string) => (value === "" ? EMPTY : value);

export function Dropdown<T extends string>({
  id,
  value,
  options,
  onChange,
  label,
  disabled,
  className,
  compact,
}: DropdownProps<T>) {
  const current = options.find((option) => option.value === value)?.label;

  function choose(inner: string) {
    const next = options.find((option) => toInner(option.value) === inner);
    if (next) onChange(next.value);
  }

  return (
    <Select value={toInner(value)} onValueChange={choose} disabled={disabled}>
      <SelectTrigger id={id} aria-label={`${label}: ${current ?? ""}`} className={cn(compact && COMPACT, className)}>
        {current}
      </SelectTrigger>
      <SelectContent className={cn(compact && "w-auto min-w-32")}>
        {options.map((option) => (
          <SelectItem key={option.value} value={toInner(option.value)}>
            {option.label}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
