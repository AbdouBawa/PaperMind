import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { getModels } from "@/features/chat/api";
import { getDocumentTypes } from "@/features/documents/api";
import { getReview } from "@/features/review/api";
import type { ReviewItem } from "@/features/review/types";
import { getUploads } from "@/features/uploads/api";
import { App } from "./App";

vi.mock("@/features/chat/api");
vi.mock("@/features/documents/api");
vi.mock("@/features/review/api");
vi.mock("@/features/uploads/api");
vi.mock("./health", () => ({ useHealth: () => ({ isError: true }) }));

function reviewItem(id: number): ReviewItem {
  return {
    upload_id: id,
    filename: `brief-${id}.pdf`,
    paperless_doc_id: null,
    chosen_type: "Sonstiges",
    ai_type: null,
    type_matches: null,
    titel: `Brief ${id}`,
    felder: [{ key: "betreff", label: "Betreff", wert: "Miete", konfidenz: 0.5, quelle: null }],
    fristen: [],
    person: null,
    truncated: false,
    model: null,
  };
}

/** Beschriftungen der oberen Reiter, samt Zahl */
const tabs = () =>
  within(screen.getAllByRole("navigation", { name: "Hauptnavigation" })[0])
    .getAllByRole("link")
    .map((link) => link.textContent);

function open(path: string) {
  window.history.pushState(null, "", path);
  render(<App />);
  return userEvent.setup();
}

beforeEach(() => {
  vi.mocked(getDocumentTypes).mockResolvedValue({ default_type: "Sonstiges", types: [] });
  vi.mocked(getUploads).mockResolvedValue([]);
  vi.mocked(getReview).mockResolvedValue([reviewItem(1), reviewItem(2)]);
});

it("zählt am Reiter „Prüfen“ mit und zeigt bei null keine Zahl, auch nach einem Seitenwechsel", async () => {
  const user = open("/pruefen");
  await screen.findByRole("heading", { name: "Zu prüfen (2)" });
  expect(tabs()).toEqual(["Übersicht", "Dokumente", "Prüfen2 offen", "Kalender", "Chat"]);

  await user.click(screen.getByRole("button", { name: "Übernehmen" }));
  expect(tabs()[2]).toBe("Prüfen1 offen");
  await user.click(screen.getByRole("button", { name: "Nächstes" }));
  await user.click(screen.getByRole("button", { name: "Verwerfen" }));
  expect(tabs()[2]).toBe("Prüfen");

  await user.click(screen.getAllByRole("link", { name: "Kalender" })[0]);
  await user.click(screen.getAllByRole("link", { name: "Prüfen" })[0]);
  expect(await screen.findByRole("heading", { name: "Zu prüfen (0)" })).toBeInTheDocument();
});

it("wählt das Modell in den Einstellungen, nicht mehr im Chat", async () => {
  vi.mocked(getModels).mockResolvedValue({ current: "gemma", available: [{ name: "gemma", loaded: true }] });
  const user = open("/chat");
  expect(screen.queryByRole("combobox", { name: /Modell/ })).not.toBeInTheDocument();

  await user.click(screen.getByRole("link", { name: "Einstellungen" }));
  expect(await screen.findByRole("combobox", { name: "Modell: gemma" })).toBeInTheDocument();
});

it("erreicht „Hochladen“ von jeder Seite mit einem Klick", async () => {
  const user = open("/gibtsnicht");
  await user.click(screen.getByRole("link", { name: "Hochladen" }));
  expect(screen.getByRole("heading", { name: "Hochladen" })).toBeInTheDocument();
});
