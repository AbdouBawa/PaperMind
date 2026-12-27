/**
 * Datumsauswahl: Popover und Calendar von shadcn/ui.
 * Werte sind Tage im Format „2026-03-14“, leer heißt: kein Datum.
 */

import { Calendar as CalendarIcon } from "lucide-react";
import { useId, useState } from "react";
import { type MonthCaptionProps, useDayPicker } from "react-day-picker";
import { cn } from "@/lib/cn";
import { DAY_FORMAT, formatDate, parseDay, todayIso } from "@/lib/format";
import { Dropdown } from "./Dropdown";
import { Button } from "./button";
import { Calendar } from "./calendar";
import { Popover, PopoverContent, PopoverTrigger } from "./popover";

// Jahre, die der Kalender anbietet: von 1990 bis zehn Jahre nach heute
const FIRST_YEAR = 1990;
const LAST_YEAR = new Date().getFullYear() + 10;

const MONTHS = Array.from({ length: 12 }, (_, month) => ({
  value: String(month),
  label: new Intl.DateTimeFormat("de-DE", { month: "long" }).format(new Date(2026, month, 1)),
}));
const YEARS = Array.from({ length: LAST_YEAR - FIRST_YEAR + 1 }, (_, index) => {
  const year = String(FIRST_YEAR + index);
  return { value: year, label: year };
});

/** Kopfzeile des Kalenders: Monat und Jahr als Auswahlmenüs */
function MonthYearCaption({ calendarMonth, className }: MonthCaptionProps) {
  const id = useId();
  const { goToMonth } = useDayPicker();
  const year = calendarMonth.date.getFullYear();
  const month = calendarMonth.date.getMonth();
  return (
    <div className={cn(className, "gap-0.5")}>
      <Dropdown
        compact
        id={`${id}-monat`}
        label="Monat"
        value={String(month)}
        options={MONTHS}
        onChange={(next) => goToMonth(new Date(year, Number(next), 1))}
      />
      <Dropdown
        compact
        id={`${id}-jahr`}
        label="Jahr"
        value={String(year)}
        options={YEARS}
        onChange={(next) => goToMonth(new Date(Number(next), month, 1))}
      />
    </div>
  );
}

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
  const today = todayIso();
  const todayBlocked = Boolean((min && today < min) || (max && today > max));

  function pick(iso: string) {
    onChange(iso);
    setOpen(false);
  }

  return (
    <Popover open={open} onOpenChange={setOpen}>
      <PopoverTrigger
        id={id}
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
        <CalendarIcon className="h-4 w-4 shrink-0 text-muted" strokeWidth={2} aria-hidden="true" />
      </PopoverTrigger>
      <PopoverContent
        align={alignEnd ? "end" : "start"}
        aria-label={`${label} wählen`}
        // Der Fokus geht beim Schließen zurück zum Feld, beim Öffnen setzt der Kalender ihn selbst auf den Tag
        onOpenAutoFocus={(event) => event.preventDefault()}
        className="w-[min(20rem,calc(100vw-1.5rem))] p-2"
      >
        <Calendar
          autoFocus
          mode="single"
          startMonth={new Date(FIRST_YEAR, 0)}
          endMonth={new Date(LAST_YEAR, 11)}
          selected={selected}
          defaultMonth={selected}
          onSelect={(date) => date && pick(todayIso(date))}
          disabled={[...(min ? [{ before: parseDay(min) }] : []), ...(max ? [{ after: parseDay(max) }] : [])]}
          components={{ MonthCaption: MonthYearCaption }}
        />
        <div className="mt-1 flex items-center justify-between border-t border-line pt-1">
          <Button variant="ghost" size="sm" disabled={!value} onClick={() => pick("")}>
            Löschen
          </Button>
          <Button variant="ghost" size="sm" className="text-ink" disabled={todayBlocked} onClick={() => pick(today)}>
            Heute
          </Button>
        </div>
      </PopoverContent>
    </Popover>
  );
}
