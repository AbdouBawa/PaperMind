/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { CalendarEvent, CalendarFeed, EventInput } from "./types";

export const getEvents = () => api<CalendarEvent[]>("/calendar/events");

export const createEvent = (input: EventInput) =>
  api<CalendarEvent>("/calendar/events", { method: "POST", body: JSON.stringify(input) });

export const updateEvent = (id: number, changes: Partial<EventInput> | { confirmed: true }) =>
  api<CalendarEvent>(`/calendar/events/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const deleteEvent = (id: number) => api<void>(`/calendar/events/${id}`, { method: "DELETE" });

export const getFeed = () => api<CalendarFeed>("/calendar/feed");

export const renewFeed = () => api<CalendarFeed>("/calendar/feed/renew", { method: "POST" });

export const CALENDAR_DOWNLOAD_URL = "/api/calendar/export.ics";
