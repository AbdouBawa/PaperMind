/** Kalenderblatt von shadcn/ui (react-day-picker), deutsch und im Stil „Karteikarte“. */

import { ChevronLeft, ChevronRight } from "lucide-react";
import type { ComponentProps } from "react";
import { DayPicker } from "react-day-picker";
import { de } from "react-day-picker/locale";
import { DAY_FORMAT } from "@/lib/format";

/** Pfeile zum Blättern zwischen den Monaten */
function MonthChevron({ orientation }: { orientation?: "up" | "down" | "left" | "right" }) {
  const Icon = orientation === "left" ? ChevronLeft : ChevronRight;
  return <Icon className="h-4 w-4" aria-hidden="true" />;
}

const NAV_BUTTON =
  "pointer-events-auto flex h-11 w-11 items-center justify-center rounded-lg text-muted transition-[background-color,transform] duration-150 ease-(--pm-spring) " +
  "hover:bg-raised hover:text-ink active:scale-90 md:h-9 md:w-9";

const CLASS_NAMES = {
  root: "relative",
  months: "relative",
  month_caption: "flex h-11 items-center justify-center md:h-9",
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
  selected: "[&>button]:bg-accent [&>button]:font-semibold [&>button]:text-on-accent [&>button]:hover:bg-accent-strong",
  today: "[&>button]:font-semibold [&>button]:underline [&>button]:underline-offset-4",
  outside: "[&>button]:text-faint",
  disabled: "[&>button]:cursor-not-allowed [&>button]:opacity-35 [&>button]:hover:bg-transparent",
};

export function Calendar({ components, ...props }: ComponentProps<typeof DayPicker>) {
  return (
    <DayPicker
      locale={de}
      weekStartsOn={1}
      showOutsideDays
      fixedWeeks
      labels={{
        labelPrevious: () => "Vorheriger Monat",
        labelNext: () => "Nächster Monat",
        labelDayButton: (date) => DAY_FORMAT.format(date),
      }}
      classNames={CLASS_NAMES}
      components={{ Chevron: MonthChevron, ...components }}
      {...props}
    />
  );
}
