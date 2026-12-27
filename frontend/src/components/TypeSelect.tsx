/**
 * Auswahl des Dokumenttyps mit Suchfeld.
 * Tastatur: Pfeiltasten wählen, Enter übernimmt, Escape schließt.
 */

import { Check, ChevronDown, Search } from "lucide-react";
import { type KeyboardEvent, useEffect, useId, useMemo, useRef, useState } from "react";
import { cn } from "../lib/cn";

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
  return text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "");
}

export function TypeSelect({ value, options, onChange, disabled, invalid, label, className }: TypeSelectProps) {
  const [open, setOpen] = useState(false);
  const [search, setSearch] = useState("");
  const [activeIndex, setActiveIndex] = useState(0);
  const rootRef = useRef<HTMLDivElement>(null);
  const buttonRef = useRef<HTMLButtonElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const listId = useId();

  const filtered = useMemo(() => {
    const needle = normalize(search.trim());
    return needle ? options.filter((option) => normalize(option).includes(needle)) : options;
  }, [options, search]);

  // Beim Öffnen: Suchfeld leeren, aktuellen Wert vormerken, Fokus ins Suchfeld
  useEffect(() => {
    if (!open) return;
    setSearch("");
    setActiveIndex(Math.max(0, value ? options.indexOf(value) : 0));
    inputRef.current?.focus();
  }, [open, options, value]);

  // Klick außerhalb schließt die Auswahl
  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", onPointerDown);
    return () => document.removeEventListener("pointerdown", onPointerDown);
  }, [open]);

  function close(returnFocus: boolean) {
    setOpen(false);
    if (returnFocus) buttonRef.current?.focus();
  }

  function choose(option: string) {
    onChange(option);
    close(true);
  }

  function onInputKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActiveIndex((index) => Math.min(index + 1, filtered.length - 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveIndex((index) => Math.max(index - 1, 0));
    } else if (event.key === "Enter") {
      event.preventDefault();
      const option = filtered[activeIndex];
      if (option) choose(option);
    } else if (event.key === "Escape") {
      event.preventDefault();
      event.stopPropagation();
      close(true);
    } else if (event.key === "Tab") {
      close(false);
    }
  }

  return (
    <div ref={rootRef} className={cn("relative", className)}>
      <button
        ref={buttonRef}
        type="button"
        disabled={disabled}
        aria-haspopup="listbox"
        aria-expanded={open}
        aria-label={`${label}: ${value ?? "nicht gewählt"}`}
        aria-invalid={invalid || undefined}
        onClick={() => setOpen((current) => !current)}
        onKeyDown={(event) => {
          if (event.key === "ArrowDown" && !open) {
            event.preventDefault();
            setOpen(true);
          }
        }}
        className={cn(
          "flex h-11 w-full items-center justify-between gap-2 rounded-lg border bg-field px-3.5 text-left text-[0.933rem]",
          "transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50",
          invalid ? "border-danger" : "border-line-strong",
        )}
      >
        <span className={cn("truncate", !value && "text-faint")}>{value ?? "Typ wählen"}</span>
        <ChevronDown
          className={cn(
            "h-4 w-4 shrink-0 text-muted transition-transform duration-200 ease-(--pm-spring)",
            open && "rotate-180",
          )}
          strokeWidth={2}
          aria-hidden="true"
        />
      </button>

      {open && (
        <div className="menu-in absolute left-0 top-[calc(100%+6px)] z-40 w-full min-w-56 rounded-xl border border-line-strong bg-pop shadow-[0_12px_28px_rgb(25_40_20/0.28)]">
          <div className="flex items-center gap-2 border-b border-line px-3">
            <Search className="h-3.5 w-3.5 shrink-0 text-faint" aria-hidden="true" />
            <input
              ref={inputRef}
              role="combobox"
              aria-expanded="true"
              aria-controls={listId}
              aria-activedescendant={filtered[activeIndex] ? `${listId}-${activeIndex}` : undefined}
              aria-label="Typ suchen"
              placeholder="Typ suchen"
              value={search}
              onChange={(event) => {
                setSearch(event.target.value);
                setActiveIndex(0);
              }}
              onKeyDown={onInputKeyDown}
              className="h-9 w-full bg-transparent text-[0.933rem] outline-none placeholder:text-faint"
            />
          </div>
          <ul id={listId} role="listbox" aria-label={label} className="max-h-60 overflow-y-auto p-1">
            {filtered.length === 0 && <li className="px-3 py-2 text-[0.933rem] text-muted">Kein Typ gefunden</li>}
            {filtered.map((option, index) => (
              <li
                key={option}
                id={`${listId}-${index}`}
                role="option"
                aria-selected={option === value}
                // onMouseDown statt onClick: Die Auswahl greift, bevor das Suchfeld den Fokus verliert
                onMouseDown={(event) => {
                  event.preventDefault();
                  choose(option);
                }}
                onMouseEnter={() => setActiveIndex(index)}
                className={cn(
                  "flex min-h-11 cursor-pointer items-center justify-between gap-2 rounded-lg px-3 text-[0.933rem] md:min-h-9",
                  index === activeIndex && "bg-accent-soft",
                  option === value && "font-medium",
                )}
              >
                {option}
                {option === value && <Check className="h-3.5 w-3.5 shrink-0 text-accent" aria-hidden="true" />}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
