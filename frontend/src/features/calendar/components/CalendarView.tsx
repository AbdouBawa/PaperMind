import FullCalendar, { type EventInput, useCalendarController } from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/react/daygrid";
import interactionPlugin from "@fullcalendar/react/interaction";
import listPlugin from "@fullcalendar/react/list";
import deLocale from "@fullcalendar/react/locales/de";
import "@fullcalendar/react/skeleton.css";
import timeGridPlugin from "@fullcalendar/react/timegrid";
import { ChevronLeft, ChevronRight, LoaderCircle, X } from "lucide-react";
import { useState } from "react";
import { IconButton } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { calendarTheme } from "./calendarTheme";

const PLUGINS = [dayGridPlugin, timeGridPlugin, listPlugin, interactionPlugin];
const VIEWS = [
  { type: "dayGridMonth", label: "Monat" },
  { type: "timeGridWeek", label: "Woche" },
  { type: "listMonth", label: "Liste" },
];

// Am Handy ist der Monat sehr eng, dort beginnt die Seite mit der Liste
const startView = () => (window.matchMedia("(max-width: 767px)").matches ? "listMonth" : "dayGridMonth");

const closeIcon = <X className="h-4 w-4" aria-hidden="true" />;

interface CalendarViewProps {
  entries: EventInput[];
  loading: boolean;
  onOpen: (id: string) => void;
  /** Klick auf einen leeren Tag, „2027-01-19“ */
  onPickDay: (day: string) => void;
}

/** Monat, Woche und Liste mit FullCalendar 7. Aufbau und Aussehen angelehnt an die Lernplattform (shadcn-Vorlage). */
export function CalendarView({ entries, loading, onOpen, onPickDay }: CalendarViewProps) {
  const controller = useCalendarController();
  const [initialView] = useState(startView);
  return (
    <section aria-label="Kalender" className="min-w-0">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <div className="flex items-center gap-1">
          <Button variant="outline" size="sm" onClick={() => controller.today()}>
            Heute
          </Button>
          <IconButton label="Zurück" onClick={() => controller.prev()}>
            <ChevronLeft className="h-5 w-5" aria-hidden="true" />
          </IconButton>
          <IconButton label="Weiter" onClick={() => controller.next()}>
            <ChevronRight className="h-5 w-5" aria-hidden="true" />
          </IconButton>
          <h2 className="ml-1 font-serif text-[1.25rem] font-medium" aria-live="polite">
            {controller.view?.title}
          </h2>
          {loading && <LoaderCircle className="ml-1 h-4 w-4 animate-spin text-muted" aria-label="Wird geladen" />}
        </div>
        <Tabs
          value={controller.view?.type ?? initialView}
          onValueChange={(view) => controller.changeView(view)}
          aria-label="Ansicht"
        >
          <TabsList className="mb-0">
            {VIEWS.map((view) => (
              <TabsTrigger key={view.type} value={view.type}>
                {view.label}
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>
      </div>
      {/* Schmal bleibt nur die Woche zum Schieben, Monat und Liste passen auf 375 px */}
      <div className="overflow-x-auto">
        <div className={controller.view?.type === "timeGridWeek" ? "min-w-[44rem]" : undefined}>
          <FullCalendar
            {...calendarTheme}
            controller={controller}
            plugins={PLUGINS}
            initialView={initialView}
            locale={deLocale}
            firstDay={1}
            weekNumbers
            weekNumberCalculation="ISO"
            height={controller.view?.type === "timeGridWeek" ? "70vh" : "auto"}
            scrollTime="07:30:00"
            dayMaxEvents={3}
            nowIndicator
            slotEventOverlap={false}
            slotHeaderFormat={{ hour: "2-digit", minute: "2-digit", hour12: false }}
            popoverCloseContent={closeIcon}
            events={entries}
            eventInteractive
            eventClick={(info) => onOpen(info.event.id)}
            dateClick={(info) => onPickDay(info.dateStr.slice(0, 10))}
          />
        </div>
      </div>
    </section>
  );
}
