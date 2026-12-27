import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { getPersons } from "@/features/persons/api";
import { getDocument, getDocumentTypes, getDocuments, getSenders } from "./api";
import { DocumentDetailPage } from "./DocumentDetailPage";
import { DocumentsPage } from "./DocumentsPage";
import type { DocumentGroup, DocumentItem, DocumentPage } from "./types";

vi.mock("./api");
vi.mock("@/features/persons/api");

function item(id: number, title: string): DocumentItem {
  return {
    id,
    title,
    document_type: "Rechnung",
    document_type_id: 1,
    correspondent: "Stadtwerke",
    created: "2026-03-14",
    added: null,
    mime_type: null,
    page_count: 1,
    original_file_name: null,
    upload_id: null,
    persons: [],
  };
}

const page = (results: DocumentItem[] = [], groups: DocumentGroup[] = [], count = results.length): DocumentPage => ({
  count,
  documents: count,
  page: 1,
  page_size: 20,
  results,
  groups,
});

beforeEach(() => {
  localStorage.clear();
  vi.mocked(getDocumentTypes).mockResolvedValue({ default_type: "Sonstiges", types: [] });
  vi.mocked(getDocuments).mockResolvedValue(page());
  vi.mocked(getSenders).mockResolvedValue([{ name: "Stadtwerke", documents: 3 }]);
  vi.mocked(getPersons).mockResolvedValue([{ id: 7, name: "Erika Mustermann", documents: 2 }]);
  // Die Detailseite soll hier nur ihren Weg zurück zeigen
  vi.mocked(getDocument).mockReturnValue(new Promise(() => {}));
});

function Address() {
  return <output data-testid="adresse">{useLocation().search}</output>;
}

function show(address: string) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={[address]}>
        <Routes>
          <Route path="/dokumente" element={<DocumentsPage />} />
          <Route path="/dokumente/:id" element={<DocumentDetailPage />} />
        </Routes>
        <Address />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  return screen.getByTestId("adresse");
}

const lastQuery = () => vi.mocked(getDocuments).mock.lastCall?.[0];

it("übernimmt die Suche in die Adresse, springt auf Seite 1 und behält andere Filter", async () => {
  const address = show("/dokumente?typ=Rechnung&seite=3");
  expect(address).toHaveTextContent("?typ=Rechnung&seite=3");
  await userEvent.type(screen.getByRole("searchbox"), "wohn");
  await waitFor(() => expect(address).toHaveTextContent("?typ=Rechnung&q=wohn"));
  // Der Abruf folgt erst nach dem Zeichnen mit der neuen Adresse
  await waitFor(() => expect(lastQuery()).toMatchObject({ q: "wohn", type: "Rechnung", page: 1 }));
});

it("filtert nach Person und Absender, auch ohne Angabe", async () => {
  const address = show("/dokumente");
  await userEvent.click(await screen.findByRole("combobox", { name: "Person: Alle Personen" }));
  await userEvent.click(await screen.findByRole("option", { name: "Erika Mustermann" }));
  expect(address).toHaveTextContent("?person=7");
  await waitFor(() => expect(lastQuery()).toMatchObject({ person_id: 7 }));

  await userEvent.click(screen.getByRole("combobox", { name: "Absender: Alle Absender" }));
  await userEvent.click(await screen.findByRole("option", { name: "ohne Angabe" }));
  expect(address).toHaveTextContent("?person=7&absender=ohne-angabe");
  await waitFor(() => expect(lastQuery()).toMatchObject({ person_id: 7, without_sender: true }));
  expect(lastQuery()?.sender).toBeUndefined();
});

it("zeigt gesetzte Filter als Marken und entfernt sie einzeln", async () => {
  const address = show("/dokumente?person=7&absender=Stadtwerke&von=2026-01-01");
  const marks = screen.getByRole("list", { name: "Gesetzte Filter" });
  expect(await within(marks).findByText("Erika Mustermann")).toBeInTheDocument();
  expect(within(marks).getByText("ab 01.01.2026")).toBeInTheDocument();
  await userEvent.click(within(marks).getByRole("button", { name: "Filter entfernen: Stadtwerke" }));
  expect(address).toHaveTextContent("?person=7&von=2026-01-01");
});

it("öffnet die Filter hinter dem Knopf und lässt dort einen Tag wählen", async () => {
  const address = show("/dokumente");
  await userEvent.click(screen.getByRole("button", { name: "Filter" }));
  const dialog = await screen.findByRole("dialog", { name: "Filtern und sortieren" });
  await userEvent.click(within(dialog).getByRole("button", { name: /^Datum von/ }));
  await userEvent.click(await screen.findByRole("button", { name: "Heute" }));
  expect(address.textContent).toMatch(/^\?von=\d{4}-\d{2}-\d{2}$/);
  await userEvent.click(within(dialog).getByRole("button", { name: "Dokumente anzeigen" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});

it("gruppiert mit Überschriften, zählt über Seiten hinweg und merkt sich die Wahl", async () => {
  const groups = [
    { value: "2026-03", count: 5, on_page: 1, continued: true },
    { value: null, count: 1, on_page: 1, continued: false },
  ];
  vi.mocked(getDocuments).mockResolvedValue(page([item(1, "Strom"), item(2, "Zettel")], groups, 25));
  show("/dokumente?seite=2");
  await userEvent.click(await screen.findByRole("combobox", { name: "Gruppierung: Nicht gruppieren" }));
  await userEvent.click(await screen.findByRole("option", { name: "Nach Monat" }));

  await waitFor(() => expect(lastQuery()).toMatchObject({ group: "month", page: 1 }));
  expect(await screen.findByRole("rowheader", { name: /März 2026 \(Fortsetzung\) 1 von 5/ })).toBeInTheDocument();
  expect(screen.getByRole("rowheader", { name: /ohne Datum 1/ })).toBeInTheDocument();
  expect(localStorage.getItem("papermind.gruppierung")).toBe("month");
});

it("führt vom Dokument zurück zur selben Liste", async () => {
  vi.mocked(getDocuments).mockResolvedValue(page([item(1, "Strom")]));
  const address = show("/dokumente?person=7&seite=2");
  await userEvent.click((await screen.findAllByRole("link", { name: /Strom/ }))[0]);
  await userEvent.click(screen.getByRole("link", { name: "Zurück zur Liste" }));
  expect(address).toHaveTextContent("?person=7&seite=2");
});

it("leert das Suchfeld, wenn die Filter zurückgesetzt werden", async () => {
  const address = show("/dokumente?q=wohn&typ=Rechnung");
  await userEvent.click(await screen.findByRole("button", { name: "Filter zurücksetzen" }));
  expect(screen.getByRole("searchbox")).toHaveValue("");
  await waitFor(() => expect(address).toBeEmptyDOMElement());
});

it("zeigt einen Brief an mehrere unter jeder Person und nennt die Zahl der Dokumente", async () => {
  localStorage.setItem("papermind.gruppierung", "person");
  const letter = { ...item(1, "Familienbrief"), persons: ["Erika Mustermann", "Max Mustermann"] };
  const groups = letter.persons.map((value) => ({ value, count: 1, on_page: 1, continued: false }));
  vi.mocked(getDocuments).mockResolvedValue({ ...page([letter, letter], groups), documents: 1 });
  show("/dokumente");
  const table = await screen.findByRole("table");
  expect(within(table).getAllByRole("link", { name: "Familienbrief" })).toHaveLength(2);
  expect(within(table).getAllByRole("cell", { name: "Erika Mustermann, Max Mustermann" })).toHaveLength(2);
  expect(screen.getByRole("navigation", { name: "Seiten" })).toHaveTextContent("1–2 von 2");
  expect(screen.getByText("1 verschiedenes Dokument")).toBeInTheDocument();
});
