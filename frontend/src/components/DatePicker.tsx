/**
 * Datumsauswahl: Kalender von react-day-picker in einem Popover von Radix.
 * Die Bibliotheken liefern Tastatur, Fokus und Screenreader, hier steht nur das Aussehen
 * im Stil „Karteikarte“ und die deutsche Beschriftung.
 * Werte sind Tage im Format „2026-03-14“, leer heißt: kein Datum.
 */

import * as Popover from "@radix-ui/react-popover";
import { Calendar, ChevronLeft, ChevronRight } from "lucide-react";
import { type ChangeEvent, useId, useState } from "react";
import { DayPicker, type DropdownProps } from "react-day-picker";
import { de } from "react-day-picker/locale";
import { cn } from "../lib/cn";
import { Dropdown } from "./Dropdown";
import { formatDate, parseDay } from "../lib/format";

const DAY_FORMAT = new Intl.DateTimeFormat("de-DE", {
  weekday: "long",
  day: "numeric",
  month: "long",
  year: "numeric",
});

function toIso(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const day = String(date.getDate()).padStart(2, "0");
  return `${date.getFullYear()}-${month}-${day}`;
}

/** Monats- und Jahresauswahl in der Kopfzeile: unser Auswahlmenü statt des eingebauten <select> */
function CaptionDropdown({ options, value, onChange, disabled, "aria-label": ariaLabel }: DropdownProps) {
  const id = useId();
  return (
    <Dropdown
      compact
      id={id}
      label={ariaLabel ?? ""}
      value={String(value ?? "")}
      disabled={disabled}
      options={(options ?? []).map((option) => ({ value: String(option.value), label: option.label }))}
      onChange={(next) => onChange?.({ target: { value: next } } as ChangeEvent<HTMLSelectElement>)}
    />
  );
}

/** Pfeile zum Blättern zwischen den Monaten */
function MonthChevron({ orientation }: { orientation?: "up" | "down" | "left" | "right" }) {
  const Icon = orientation === "left" ? ChevronLeft : ChevronRight;
  return <Icon className="h-4 w-4" aria-hidden="true" />;
}

// Jahre, die der Kalender anbietet: von 1990 bis zehn Jahre nach heute
const FIRST_YEAR = 1990;
const YEARS_AHEAD = 10;

const NAV_BUTTON =
  "pointer-events-auto flex h-11 w-11 items-center justify-center rounded-lg text-muted transition-[background-color,transform] duration-150 ease-(--pm-spring) " +
  "hover:bg-raised hover:text-ink active:scale-90 md:h-9 md:w-9";

interface DatePickerProps {
  /** Wird mit `<label htmlFor={id}>` verknüpft. */
  id: string;
  value: string;
  onChange: (value: string) => void;
  /** Beschriftung für Screenreader, z. B. „Datum von“. */
  label: string;
  /** Frühester und spätester wählbarer Tag („2026-03-14“) */
  min?: string;
  max?: string;
  /** Kalender rechtsbündig zum Feld öffnen (für Felder in der rechten Spalte) */
  alignEnd?: boolean;
  disabled?: boolean;
  className?: string;
}

export function DatePicker({ id, value, onChange, label, min, max, alignEnd, disabled, className }: DatePickerProps) {
  const [open, setOpen] = useState(false);
  const selected = value ? parseDay(value) : undefined;
  const [today] = useState(() => new Date());
  const todayIso = toIso(today);
  const outOfRange = (iso: string) => Boolean((min && iso < min) || (max && iso > max));

  function pick(iso: string) {
    onChange(iso);
    setOpen(false);
  }

  return (
    <Popover.Root open={open} onOpenChange={setOpen}>
      <Popover.Trigger asChild>
        <button
          id={id}
          type="button"
          disabled={disabled}
          aria-label={`${label}: ${selected ? DAY_FORMAT.format(selected) : "kein Datum gewählt"}`}
          className={cn(
            "flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-line-strong bg-field pl-3.5 pr-3 text-left text-[0.933rem]",
            "transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50 data-[state=open]:border-accent",
            className,
          )}
        >
          <span className={cn("num truncate", value ? "text-ink" : "text-faint")}>
            {value ? formatDate(value) : "Datum wählen"}
          </span>
          <Calendar className="h-4 w-4 shrink-0 text-muted" strokeWidth={2} aria-hidden="true" />
        </button>
      </Popover.Trigger>

      <Popover.Portal>
        <Popover.Content
          align={alignEnd ? "end" : "start"}
          sideOffset={6}
          collisionPadding={12}
          aria-label={`${label} wählen`}
          // Der Fokus geht beim Schließen zurück zum Feld, beim Öffnen setzt der Kalender ihn selbst auf den Tag
          onOpenAutoFocus={(event) => event.preventDefault()}
          className="menu-in z-50 w-[min(20rem,calc(100vw-1.5rem))] rounded-xl border border-line-strong bg-pop p-2 text-ink shadow-[0_12px_28px_rgb(25_40_20/0.28)]"
        >
          <DayPicker
            autoFocus
            mode="single"
            locale={de}
            weekStartsOn={1}
            captionLayout="dropdown"
            startMonth={new Date(FIRST_YEAR, 0)}
            endMonth={new Date(today.getFullYear() + YEARS_AHEAD, 11)}
            showOutsideDays
            fixedWeeks
            selected={selected}
            defaultMonth={selected ?? today}
            onSelect={(date) => date && pick(toIso(date))}
            disabled={[...(min ? [{ before: parseDay(min) }] : []), ...(max ? [{ after: parseDay(max) }] : [])]}
            labels={{
              labelPrevious: () => "Vorheriger Monat",
              labelNext: () => "Nächster Monat",
              labelMonthDropdown: () => "Monat",
              labelYearDropdown: () => "Jahr",
              labelDayButton: (date) => DAY_FORMAT.format(date),
            }}
            components={{
              Dropdown: CaptionDropdown,
              Chevron: MonthChevron,
            }}
            classNames={{
              root: "relative",
              months: "relative",
              month_caption: "flex h-11 items-center justify-center md:h-9",
              dropdowns: "flex items-center justify-center gap-0.5",
              caption_label: "font-serif text-[1.0625rem] font-medium",
              // Die Leiste liegt über der Kopfzeile, nur die Pfeilknöpfe fangen Klicks (sonst sind Monat und Jahr nicht erreichbar)
              nav: "pointer-events-none absolute inset-x-0 top-0 flex items-center justify-between",
              button_previous: NAV_BUTTON,
              button_next: NAV_BUTTON,
              month_grid: "mt-1 w-full border-collapse",
              weekday: "h-8 text-center text-[0.8125rem] font-medium text-muted",
              day: "p-0 text-center",
              day_button:
                "num mx-auto flex h-10 w-10 items-center justify-center rounded-lg text-[0.9375rem] transition-[background-color,transform] duration-150 ease-(--pm-spring) " +
                "hover:bg-accent-soft active:scale-90 md:h-9 md:w-9",
              // Klassen ausgeschrieben, weil Tailwind zusammengesetzte Namen nicht findet
              selected:
                "[&>button]:bg-accent [&>button]:font-semibold [&>button]:text-on-accent [&>button]:hover:bg-accent-strong",
              today: "[&>button]:font-semibold [&>button]:underline [&>button]:underline-offset-4",
              outside: "[&>button]:text-faint",
              disabled: "[&>button]:cursor-not-allowed [&>button]:opacity-35 [&>button]:hover:bg-transparent",
            }}
          />
          <div className="mt-1 flex items-center justify-between border-t border-line px-1 pt-1">
            <button
              type="button"
              disabled={!value}
              onClick={() => pick("")}
              className="h-11 rounded-lg px-3 text-[0.9rem] font-medium text-muted transition-colors duration-150 hover:bg-raised hover:text-ink disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent md:h-9"
            >
              Löschen
            </button>
            <button
              type="button"
              disabled={outOfRange(todayIso)}
              onClick={() => pick(todayIso)}
              className="h-11 rounded-lg px-3 text-[0.9rem] font-semibold text-ink transition-colors duration-150 hover:bg-raised disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent md:h-9"
            >
              Heute
            </button>
          </div>
        </Popover.Content>
      </Popover.Portal>
    </Popover.Root>
  );
}
