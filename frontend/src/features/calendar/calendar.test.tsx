import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { deleteTask, getTasks, updateTask } from "@/features/tasks/api";
import type { Task } from "@/features/tasks/types";
import { todayIso } from "@/lib/format";
import { CalendarPage } from "./CalendarPage";
import { createEvent, deleteEvent, getEvents, getFeed, renewFeed } from "./api";
import { eventEntry, taskEntry } from "./entries";
import type { CalendarEvent } from "./types";

vi.mock("@/features/tasks/api");
vi.mock("./api");

const task: Task = {
  id: 3,
  paperless_doc_id: 4,
  description: "Rechnung zahlen",
  due_date: todayIso(),
  priority: "mittel",
  status: "offen",
  source: "ki",
  upload_id: 1,
  needs_review: false,
  explanation: null,
  place: null,
  created_at: "2026-12-01T08:00:00Z",
};
const event: CalendarEvent = {
  id: 7,
  title: "Zahnarzt",
  day: todayIso(),
  start: "14:30",
  end: null,
  place: null,
  note: null,
  source: "ki",
  paperless_doc_id: 4,
  upload_id: 1,
  needs_review: true,
  explanation: "Uhrzeit nicht belegt",
  created_at: "2026-12-01T08:00:00Z",
};

function show() {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <CalendarPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return userEvent.setup();
}

beforeEach(() => {
  vi.resetAllMocks();
  vi.mocked(getTasks).mockResolvedValue([task]);
  vi.mocked(getEvents).mockResolvedValue([event]);
});

describe("Einträge", () => {
  it("lässt Aufgaben ohne Datum weg und markiert Ungeprüftes", () => {
    expect(taskEntry({ ...task, due_date: null })).toBeNull();
    expect(taskEntry(task)).toMatchObject({ title: "Rechnung zahlen", allDay: true });
    expect(eventEntry(event)).toMatchObject({ title: "? Zahnarzt", start: `${todayIso()}T14:30`, allDay: false });
  });
});

describe("Kalenderseite", () => {
  it("löscht eine Aufgabe erst nach der Rückfrage", async () => {
    const user = show();
    await user.click(await screen.findByText("Rechnung zahlen"));

    await user.click(screen.getByRole("button", { name: "Löschen" }));
    expect(deleteTask).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Ja, löschen" }));

    expect(vi.mocked(deleteTask).mock.calls[0][0]).toBe(3);
  });

  it("hakt eine Aufgabe im Dialog ab", async () => {
    const user = show();
    await user.click(await screen.findByText("Rechnung zahlen"));
    await user.click(screen.getByRole("checkbox", { name: "Erledigt" }));
    await user.click(screen.getByRole("button", { name: "Speichern" }));
    expect(updateTask).toHaveBeenCalledWith(3, expect.objectContaining({ status: "erledigt" }));
  });

  it("öffnet auch einen von der KI erkannten Termin zum Löschen", async () => {
    const user = show();
    await user.click(await screen.findByText("? Zahnarzt"));
    expect(screen.getByText(/Uhrzeit nicht belegt/)).toHaveTextContent("Bitte prüfen");
    expect(screen.getByRole("link", { name: "Dokument öffnen" })).toHaveAttribute("href", "/dokumente/4");
    await user.click(screen.getByRole("button", { name: "Löschen" }));
    await user.click(screen.getByRole("button", { name: "Ja, löschen" }));
    expect(vi.mocked(deleteEvent).mock.calls[0][0]).toBe(7);
  });

  it("legt einen Termin an und lehnt eine Endzeit vor dem Beginn ab", async () => {
    const user = show();
    await user.click(screen.getByRole("button", { name: "Neuer Termin" }));
    await user.type(screen.getByLabelText("Titel"), "Zoo");
    await user.type(screen.getByLabelText("Beginn"), "10:00");
    await user.type(screen.getByLabelText("Ende"), "09:00");
    expect(screen.getByRole("button", { name: "Speichern" })).toBeDisabled();
    await user.clear(screen.getByLabelText("Ende"));
    await user.click(screen.getByRole("button", { name: "Speichern" }));
    expect(vi.mocked(createEvent).mock.calls[0][0]).toMatchObject({ title: "Zoo", start: "10:00", end: null });
  });

  it("bleibt bei einem Ladefehler und beim Blättern stehen und bietet „Erneut versuchen“", async () => {
    vi.mocked(getEvents).mockRejectedValueOnce(new Error("aus"));
    const user = show();
    expect(await screen.findByText("Rechnung zahlen")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Weiter" }));
    await user.click(screen.getByRole("button", { name: "Heute" }));
    expect(screen.getByText("Rechnung zahlen")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Erneut versuchen" }));
    expect(await screen.findByText("? Zahnarzt")).toBeInTheDocument();
  });

  it("ersetzt den Abo-Link erst nach der Rückfrage", async () => {
    vi.mocked(getFeed).mockResolvedValue({ path: "/api/calendar/feed/alt.ics" });
    vi.mocked(renewFeed).mockResolvedValue({ path: "/api/calendar/feed/neu.ics" });
    const user = show();
    await user.click(screen.getByRole("button", { name: "Exportieren" }));
    const link = await screen.findByLabelText<HTMLInputElement>("Abo-Link");
    expect(link.value).toBe(`${window.location.origin}/api/calendar/feed/alt.ics`);
    await user.click(screen.getByRole("button", { name: "Neuen Link erstellen" }));
    expect(renewFeed).not.toHaveBeenCalled();
    await user.click(screen.getByRole("button", { name: "Neuen Link erstellen" }));
    await waitFor(() => expect(link.value).toContain("neu.ics"));
  });
});
