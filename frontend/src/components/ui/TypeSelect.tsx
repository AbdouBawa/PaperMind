/**
 * Auswahl des Dokumenttyps mit Suchfeld: Popover und Command von shadcn/ui.
 * Tastatur: Pfeiltasten wählen, Enter übernimmt, Escape schließt.
 */

import { Check, ChevronDown } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/cn";
import { Command, CommandEmpty, CommandInput, CommandItem, CommandList } from "./command";
import { Popover, PopoverContent, PopoverTrigger } from "./popover";

interface TypeSelectProps {
  /** Aktueller Typ. `null` heißt: noch nichts gewählt. */
  value: string | null;
  options: string[];
  onChange: (value: string) => void;
  disabled?: boolean;
  /** Markiert das Feld als fehlerhaft, z. B. wenn die Pflichtauswahl fehlt. */
  invalid?: boolean;
  /** Beschriftung für Screenreader, z. B. „Typ für rechnung.pdf“. */
  label: string;
  className?: string;
}

/** Vergleich ohne Groß-/Kleinschreibung und ohne Umlautpunkte („kund“ findet „Kündigung“). */
function normalize(text: string): string {
  return text.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "");
}

const matches = (option: string, search: string) => (normalize(option).includes(normalize(search.trim())) ? 1 : 0);

export function TypeSelect({ value, options, onChange, disabled, invalid, label, className }: TypeSelectProps) {
  const [open, setOpen] = useState(false);

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger
        disabled={disabled}
        aria-label={`${label}: ${value ?? "nicht gewählt"}`}
        aria-invalid={invalid ? true : undefined}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setOpen(true);
          }
        }}
        className={cn(
          "group flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-line-strong bg-field px-3.5 text-left text-[0.933rem]",
          "transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50 aria-invalid:border-danger",
          className,
        )}
      >
        <span className={cn("truncate", !value && "text-faint")}>{value ?? "Typ wählen"}</span>
        <ChevronDown
          className="h-4 w-4 shrink-0 text-muted transition-transform duration-200 ease-(--pm-spring) group-data-[state=open]:rotate-180"
          strokeWidth={2}
          aria-hidden="true"
        />
      </PopoverTrigger>
      <PopoverContent aria-label={`${label} wählen`} className="w-(--radix-popover-trigger-width) min-w-56">
        <Command label="Typ suchen" filter={matches} defaultValue={value ?? undefined}>
          <CommandInput placeholder="Typ suchen" />
          <CommandList label={label}>
            <CommandEmpty>Kein Typ gefunden</CommandEmpty>
            {options.map((option) => (
              <CommandItem
                key={option}
                value={option}
                className={cn(option === value && "font-medium")}
                onSelect={() => {
                  onChange(option);
                  setOpen(false);
                }}
              >
                {option}
                {option === value && <Check className="h-3.5 w-3.5 shrink-0 text-accent" aria-hidden="true" />}
              </CommandItem>
            ))}
          </CommandList>
        </Command>
      </PopoverContent>
    </Popover>
  );
}
