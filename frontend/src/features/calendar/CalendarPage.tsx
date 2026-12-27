/** Kalender: Aufgaben mit Fälligkeit, erkannte und eigene Termine. Ein Klick öffnet den Eintrag. */

import { CalendarPlus, Share } from "lucide-react";
import { useState } from "react";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { TaskEditDialog } from "@/features/tasks/components/TaskEditDialog";
import { useTasks } from "@/features/tasks/queries";
import type { Task } from "@/features/tasks/types";
import { todayIso } from "@/lib/format";
import { CalendarView } from "./components/CalendarView";
import { EventDialog } from "./components/EventDialog";
import { ExportDialog } from "./components/ExportDialog";
import { eventEntry, taskEntry } from "./entries";
import { useEvents } from "./queries";
import type { CalendarEvent } from "./types";

/** Was gerade offen ist: eine Aufgabe, ein Termin oder ein neuer Termin an einem Tag. */
type Opened = { task: Task } | { event: CalendarEvent | null; day: string } | null;

export function CalendarPage() {
  const tasks = useTasks();
  const events = useEvents();
  const [opened, setOpened] = useState<Opened>(null);
  const [exporting, setExporting] = useState(false);
  const failed = [tasks, events].filter((query) => query.isError);
  const entries = [
    ...(tasks.data ?? []).map((task) => taskEntry(task)).filter((entry) => entry !== null),
    ...(events.data ?? []).map(eventEntry),
  ];

  function open(id: string) {
    const [kind, number] = id.split("-");
    const task = kind === "aufgabe" ? tasks.data?.find((item) => item.id === Number(number)) : undefined;
    const event = kind === "termin" ? events.data?.find((item) => item.id === Number(number)) : undefined;
    if (task) setOpened({ task });
    else if (event) setOpened({ event, day: event.day });
  }
  const create = (day: string) => setOpened({ event: null, day });
  const close = () => setOpened(null);

  return (
    <>
      <PageHeader
        title="Kalender"
        actions={
          <>
            <Button variant="outline" onClick={() => setExporting(true)}>
              <Share className="h-4 w-4" aria-hidden="true" />
              Exportieren
            </Button>
            <Button onClick={() => create(todayIso())}>
              <CalendarPlus className="h-4 w-4" aria-hidden="true" />
              Neuer Termin
            </Button>
          </>
        }
      />
      {failed.length > 0 && (
        <ErrorState
          className="mb-4"
          title="Der Kalender ist unvollständig"
          error={failed[0].error}
          onRetry={() => failed.forEach((query) => void query.refetch())}
        />
      )}
      {/* Bleibt immer stehen, auch beim Laden und bei Fehlern */}
      <CalendarView entries={entries} loading={tasks.isPending || events.isPending} onOpen={open} onPickDay={create} />
      <p className="mt-3 text-[0.867rem] text-muted">
        Dunkel sind Termine, farbig sind Aufgaben (rot: überfällig, braun: diese Woche). Ein „?“ davor heißt: bitte
        prüfen. Aufgaben ohne Datum stehen nur in der Übersicht.
      </p>
      {opened && "task" in opened && <TaskEditDialog key={opened.task.id} task={opened.task} onClose={close} />}
      {opened && "event" in opened && (
        <EventDialog key={opened.event?.id ?? opened.day} event={opened.event} day={opened.day} onClose={close} />
      )}
      <ExportDialog open={exporting} onClose={() => setExporting(false)} />
    </>
  );
}
