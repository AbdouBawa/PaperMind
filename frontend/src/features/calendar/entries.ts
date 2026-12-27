/** Aufgaben und Termine als Einträge für FullCalendar. */

import type { EventInput as CalendarEntry } from "@fullcalendar/react";
import { type Urgency, dueUrgency } from "@/features/tasks/due";
import type { Task } from "@/features/tasks/types";
import type { CalendarEvent } from "./types";

const TASK_COLORS: Record<Urgency, [string, string]> = {
  ueberfaellig: ["var(--pm-danger)", "#fff"],
  diese_woche: ["var(--pm-warn)", "#fff"],
  spaeter: ["var(--pm-line-strong)", "#fff"],
  ohne_frist: ["var(--pm-line-strong)", "#fff"],
  erledigt: ["var(--pm-raised)", "var(--pm-faint)"],
};

const marked = (text: string, needsReview: boolean) => (needsReview ? `? ${text}` : text);

export function taskEntry(task: Task, today?: Date): CalendarEntry | null {
  if (!task.due_date) return null;
  const [color, contrastColor] = TASK_COLORS[dueUrgency(task.due_date, task.status, today)];
  const done = task.status === "erledigt";
  return {
    id: `aufgabe-${task.id}`,
    title: done ? `✓ ${task.description}` : marked(task.description, task.needs_review),
    start: task.due_date,
    allDay: true,
    color,
    contrastColor,
  };
}

export function eventEntry(event: CalendarEvent): CalendarEntry {
  return {
    id: `termin-${event.id}`,
    title: marked(event.title, event.needs_review),
    start: event.start ? `${event.day}T${event.start}` : event.day,
    ...(event.end ? { end: `${event.day}T${event.end}` } : {}),
    allDay: !event.start,
    color: "var(--pm-accent)",
    contrastColor: "var(--pm-on-accent)",
  };
}
