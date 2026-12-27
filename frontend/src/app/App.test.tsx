import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { getModels, searchDocuments } from "@/features/chat/api";
import { getDocumentTypes, getDocuments } from "@/features/documents/api";
import { decideField } from "@/features/records/api";
import type { DocumentRecord } from "@/features/records/types";
import { getReview } from "@/features/review/api";
import type { ReviewItem } from "@/features/review/types";
import { getUploads } from "@/features/uploads/api";
import { App } from "./App";

vi.mock("@/features/chat/api");
vi.mock("@/features/documents/api");
vi.mock("@/features/records/api");
vi.mock("@/features/review/api");
vi.mock("@/features/uploads/api");
vi.mock("@/features/auth/queries", () => ({
  useAuthStatus: () => ({ data: { password_set: false, logged_in: false } }),
}));
const health = vi.hoisted(() => ({ current: {} }));
vi.mock("./health", () => ({ useHealth: () => health.current }));

function reviewItem(id: number): ReviewItem {
  return {
    upload_id: id,
    filename: `brief-${id}.pdf`,
    paperless_doc_id: null,
    title: `Brief ${id}`,
    fields: [
      {
        key: "absender",
        label: "Absender",
        kind: "text",
        value: null,
        proposal: "Vermieter",
        confidence: 0.5,
        reference: null,
        source: "ki",
        open: true,
        mirrored: false,
      },
    ],
    person: null,
    truncated: false,
    model: null,
  };
}

const decided = (uploadId: number): DocumentRecord => ({
  upload_id: uploadId,
  fields: [],
  person: null,
  needs_review: false,
  history: [],
  sync: { automatic: false, protected: false, waiting: 0, error: null },
});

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
  health.current = { isError: true };
  vi.mocked(getDocumentTypes).mockResolvedValue({ default_type: "Sonstiges", types: [] });
  vi.mocked(getUploads).mockResolvedValue([]);
  vi.mocked(getReview).mockResolvedValue([reviewItem(1), reviewItem(2)]);
});

it("zählt am Reiter „Prüfen“ mit und zeigt nach jeder Entscheidung das nächste Dokument", async () => {
  vi.mocked(decideField).mockImplementation((uploadId) => {
    vi.mocked(getReview).mockResolvedValue(uploadId === 1 ? [reviewItem(2)] : []);
    return Promise.resolve(decided(uploadId));
  });
  const user = open("/pruefen");
  await screen.findByRole("heading", { name: "Zu prüfen (2)" });
  expect(tabs()).toEqual(["Übersicht", "Dokumente", "Prüfen2 offen", "Kalender", "Chat"]);

  await user.click(screen.getByRole("button", { name: "Übernehmen" }));
  expect(decideField).toHaveBeenLastCalledWith(1, "absender", "Vermieter");
  await screen.findByText("Brief 2");
  expect(tabs()[2]).toBe("Prüfen1 offen");
  await user.click(screen.getByRole("button", { name: "Verwerfen" }));
  expect(decideField).toHaveBeenLastCalledWith(2, "absender", null);
  expect(await screen.findByRole("heading", { name: "Zu prüfen (0)" })).toBeInTheDocument();
  expect(tabs()[2]).toBe("Prüfen");
});

it("überschreibt mit „Alles stimmt“ keine geöffnete Eingabe", async () => {
  const item = reviewItem(1);
  item.fields.push({ ...item.fields[0], key: "betreff", label: "Betreff", proposal: "Abschlag" });
  vi.mocked(getReview).mockResolvedValue([item]);
  const user = open("/pruefen");
  const all = await screen.findByRole("button", { name: "Alles stimmt" });
  await user.click(screen.getAllByRole("button", { name: "Ändern" })[0]);
  expect(all).toBeDisabled();
  await user.click(screen.getByRole("button", { name: "Abbrechen" }));
  expect(all).toBeEnabled();
});

it("wählt das Modell in den Einstellungen, nicht mehr im Chat", async () => {
  vi.mocked(getModels).mockResolvedValue({ current: "gemma", available: [{ name: "gemma", loaded: true }] });
  const user = open("/chat");
  expect(screen.queryByRole("combobox", { name: /Modell/ })).not.toBeInTheDocument();

  await user.click(screen.getByRole("link", { name: "Einstellungen" }));
  expect(await screen.findByRole("combobox", { name: "Modell: gemma" })).toBeInTheDocument();
});

it("sucht aus der Kopfzeile in Dokumenten und Textstellen", async () => {
  vi.mocked(getDocuments).mockResolvedValue({ count: 0, documents: 0, page: 1, page_size: 5, results: [], groups: [] });
  vi.mocked(searchDocuments).mockResolvedValue({ query: "Kaution", hits: [] });
  const user = open("/kalender");
  await user.type(screen.getByRole("searchbox", { name: "Alles durchsuchen" }), "Kaution{Enter}");
  expect(screen.getByRole("heading", { name: "Suche: „Kaution“" })).toBeInTheDocument();
  expect(await screen.findByText("Kein Dokument")).toBeInTheDocument();
  expect(searchDocuments).toHaveBeenCalledWith("Kaution");
  expect(screen.getByRole("link", { name: "Im Chat fragen" })).toHaveAttribute("href", "/chat?frage=Kaution");
});

it("zeigt oben, dass die KI aus ist, und führt zum Starten", () => {
  health.current = { data: { paperless: { reachable: true, detail: null }, ai: { reachable: false } } };
  open("/gibtsnicht");
  expect(screen.getByText("Paperless verbunden")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "KI ist aus" })).toHaveAttribute("href", "/einstellungen");
});

it("erreicht „Hochladen“ von jeder Seite mit einem Klick", async () => {
  const user = open("/gibtsnicht");
  await user.click(screen.getByRole("link", { name: "Hochladen" }));
  expect(screen.getByRole("heading", { name: "Hochladen" })).toBeInTheDocument();
});
