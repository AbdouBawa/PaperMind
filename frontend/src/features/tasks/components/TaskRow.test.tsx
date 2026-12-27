import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it, vi } from "vitest";
import type { Task } from "@/features/tasks/types";
import { TaskRow } from "./TaskRow";

const TODAY = new Date(2026, 10, 16);

function makeTask(changes: Partial<Task> = {}): Task {
  return {
    id: 1,
    paperless_doc_id: null,
    description: "Rechnung zahlen",
    due_date: null,
    priority: "mittel",
    status: "offen",
    source: "manuell",
    upload_id: null,
    needs_review: false,
    explanation: null,
    place: null,
    created_at: "2026-11-10T08:00:00Z",
    ...changes,
  };
}

function setup(task: Task) {
  const handlers = { onToggle: vi.fn(), onDelete: vi.fn(), onEdit: vi.fn(), onConfirm: vi.fn() };
  render(
    <MemoryRouter>
      <ul>
        <TaskRow task={task} today={TODAY} {...handlers} />
      </ul>
    </MemoryRouter>,
  );
  return { ...handlers, user: userEvent.setup() };
}

describe("Aufgabenfarben nach Fälligkeit", () => {
  it("färbt überfällige Aufgaben rot", () => {
    setup(makeTask({ due_date: "2026-11-13" }));

    const label = screen.getByText("seit 3 Tagen überfällig");
    expect(label).toHaveClass("text-danger");
    expect(screen.getByRole("listitem")).toHaveAttribute("data-urgency", "ueberfaellig");
  });

  it("färbt diese Woche fällige Aufgaben gelb", () => {
    setup(makeTask({ due_date: "2026-11-19" }));

    expect(screen.getByText("in 3 Tagen")).toHaveClass("text-warn");
  });

  it("zeigt spätere Aufgaben neutral mit Datum", () => {
    setup(makeTask({ due_date: "2026-12-24" }));

    const label = screen.getByText("24.12.2026");
    expect(label).toHaveClass("text-muted");
    expect(label).not.toHaveClass("text-danger");
    expect(label).not.toHaveClass("text-warn");
  });

  it("färbt erledigte Aufgaben nicht mehr, auch wenn die Frist vorbei ist", () => {
    setup(makeTask({ due_date: "2026-11-01", status: "erledigt" }));

    expect(screen.getByRole("checkbox")).toBeChecked();
    expect(screen.getByText("war fällig am 01.11.2026")).toHaveClass("text-faint");
    expect(screen.getByRole("listitem")).toHaveAttribute("data-urgency", "erledigt");
  });
});

describe("Aufgabenzeile", () => {
  it("meldet Abhaken und Löschen", async () => {
    const task = makeTask();
    const { user, onToggle, onDelete } = setup(task);

    await user.click(screen.getByRole("checkbox", { name: "Rechnung zahlen" }));
    await user.click(screen.getByRole("button", { name: "Aufgabe „Rechnung zahlen“ löschen" }));

    expect(onToggle).toHaveBeenCalledWith(task);
    expect(onDelete).toHaveBeenCalledWith(task);
  });

  it("zeigt bei unsicheren Fristen den Rechenweg und „Stimmt so“", async () => {
    const task = makeTask({ needs_review: true, explanation: "Berechnet aus „innerhalb eines Monats“" });
    const { user, onConfirm } = setup(task);

    expect(screen.getByText(/innerhalb eines Monats/)).toHaveTextContent("Bitte prüfen");
    await user.click(screen.getByRole("button", { name: "Stimmt so" }));

    expect(onConfirm).toHaveBeenCalledWith(task);
  });

  it("verlinkt auf das zugehörige Dokument", () => {
    setup(makeTask({ paperless_doc_id: 4 }));

    expect(screen.getByRole("link", { name: "Dokument öffnen" })).toHaveAttribute("href", "/dokumente/4");
  });
});
