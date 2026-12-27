/**
 * Auswahlmenü für kurze Listen (Filter, Sortierung, Priorität) auf Basis von Radix Select.
 * Radix liefert Tastatur (Pfeile, Pos1/Ende, Buchstaben, Enter, Escape), Fokus und Screenreader,
 * hier steht nur das Aussehen im Stil „Karteikarte“.
 */

import * as Select from "@radix-ui/react-select";
import { Check, ChevronDown } from "lucide-react";
import { cn } from "../lib/cn";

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
  const current = options.find((option) => option.value === value);

  function choose(inner: string) {
    const next = options.find((option) => toInner(option.value) === inner);
    if (next) onChange(next.value);
  }

  return (
    <Select.Root value={toInner(value)} onValueChange={choose} disabled={disabled}>
      <Select.Trigger
        id={id}
        aria-label={`${label}: ${current?.label ?? ""}`}
        className={cn(
          "group flex items-center justify-between gap-2 rounded-lg text-left text-ink",
          "transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-50",
          compact
            ? "h-11 gap-1 px-2 font-serif text-[1.0625rem] font-medium hover:bg-raised data-[state=open]:bg-raised md:h-9"
            : "h-11 w-full border border-line-strong bg-field pl-3.5 pr-3 text-[0.933rem] hover:border-faint data-[state=open]:border-accent",
          className,
        )}
      >
        <span className="truncate">{current?.label}</span>
        <Select.Icon asChild>
          <ChevronDown
            className="h-4 w-4 shrink-0 text-muted transition-transform duration-200 ease-(--pm-spring) group-data-[state=open]:rotate-180"
            strokeWidth={2}
            aria-hidden="true"
          />
        </Select.Icon>
      </Select.Trigger>

      <Select.Portal>
        <Select.Content
          position="popper"
          sideOffset={6}
          collisionPadding={12}
          className={cn(
            "menu-in z-50 max-h-(--radix-select-content-available-height) overflow-hidden rounded-xl border border-line-strong bg-pop text-ink shadow-[0_12px_28px_rgb(25_40_20/0.28)]",
            compact ? "min-w-32" : "w-(--radix-select-trigger-width) min-w-44",
          )}
        >
          <Select.Viewport className="max-h-64 p-1">
            {options.map((option) => (
              <Select.Item
                key={option.value}
                value={toInner(option.value)}
                className={cn(
                  "flex min-h-11 cursor-pointer select-none items-center justify-between gap-3 rounded-lg px-3 text-[0.933rem] outline-none md:min-h-9",
                  "data-[highlighted]:bg-accent-soft data-[state=checked]:font-semibold",
                )}
              >
                <Select.ItemText>{option.label}</Select.ItemText>
                <Select.ItemIndicator>
                  <Check className="h-4 w-4 shrink-0 text-accent" strokeWidth={2.25} aria-hidden="true" />
                </Select.ItemIndicator>
              </Select.Item>
            ))}
          </Select.Viewport>
        </Select.Content>
      </Select.Portal>
    </Select.Root>
  );
}
