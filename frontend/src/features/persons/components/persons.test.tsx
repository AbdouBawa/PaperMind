import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { createPerson, deletePerson, getPersons, setDocumentPerson } from "@/features/persons/api";
import type { DocumentPerson } from "@/features/persons/types";
import { PersonList } from "./PersonList";
import { PersonPicker } from "./PersonPicker";
import { PersonQuestion } from "./PersonQuestion";

vi.mock("@/features/persons/api");

beforeEach(() => vi.clearAllMocks());

function show(ui: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );
  return userEvent.setup();
}

const erika = { id: 1, name: "Erika Mustermann", documents: 2 };
const max = { id: 2, name: "Max Mustermann", documents: 1 };
const paul = { id: 3, name: "Paul Beispiel", documents: 0 };

const family: DocumentPerson = {
  upload_id: 7,
  status: "unklar",
  persons: [],
  read_name: "Familie Mustermann",
  candidates: [erika, max],
  preselected: [1, 2],
  several: true,
  remembered: true,
  needs_review: true,
};

it("löscht eine Person mit Dokumenten erst nach der Wahl, wem sie danach gehören", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika, { id: 2, name: "Max Beispiel", documents: 0 }]);
  vi.mocked(deletePerson).mockResolvedValue(undefined);
  const user = show(<PersonList />);

  await user.click(await screen.findByRole("button", { name: "Erika Mustermann löschen" }));
  const confirm = screen.getByRole("button", { name: "Löschen" });
  expect(confirm).toBeDisabled();
  await user.click(screen.getByRole("combobox"));
  await user.click(screen.getByRole("option", { name: "ohne Person" }));
  await user.click(confirm);
  expect(deletePerson).toHaveBeenCalledWith(1, { without_person: true });
});

it("führt vom Namen zu den Dokumenten der Person", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika]);
  show(<PersonList />);
  const link = await screen.findByRole("link", { name: /Erika Mustermann/ });
  expect(link).toHaveAttribute("href", "/dokumente?person=1");
});

it("beantwortet die Rückfrage mit einem Klick auf die mögliche Person", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika]);
  const link: DocumentPerson = {
    upload_id: 7,
    status: "unklar",
    persons: [],
    read_name: "Frau E. Mustermann",
    candidates: [erika],
    preselected: [],
    several: false,
    remembered: false,
    needs_review: true,
  };
  vi.mocked(setDocumentPerson).mockResolvedValue({ ...link, status: "zugeordnet", persons: [erika] });
  const user = show(<PersonQuestion link={link} />);
  await user.click(screen.getByRole("button", { name: "Ist Erika Mustermann" }));
  expect(setDocumentPerson).toHaveBeenCalledWith(7, { person_ids: [1] });
});

it("fragt bei einer Familie mit Mehrfachauswahl und speichert alle auf einmal", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika, max, paul]);
  vi.mocked(setDocumentPerson).mockResolvedValue({ ...family, status: "zugeordnet", persons: [erika, paul] });
  const user = show(<PersonQuestion link={family} />);
  expect(await screen.findByRole("checkbox", { name: "Paul Beispiel" })).not.toBeChecked();
  expect(screen.getByRole("checkbox", { name: "Erika Mustermann" })).toBeChecked();
  expect(screen.queryByRole("button", { name: "Ist Erika Mustermann" })).not.toBeInTheDocument();

  await user.click(screen.getByRole("checkbox", { name: "Max Mustermann" }));
  await user.click(screen.getByRole("checkbox", { name: "Paul Beispiel" }));
  expect(setDocumentPerson).not.toHaveBeenCalled();
  await user.click(screen.getByRole("button", { name: "2 Personen zuordnen" }));
  expect(setDocumentPerson).toHaveBeenCalledWith(7, { person_ids: [1, 3] });
});

it("kreuzt eine neu angelegte Person in der Rückfrage gleich an", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika]);
  vi.mocked(createPerson).mockResolvedValue(max);
  const user = show(<PersonPicker link={{ ...family, candidates: [erika], preselected: [1] }} />);
  await user.click(screen.getByRole("button", { name: "Neue Person …" }));
  await user.type(screen.getByRole("textbox"), "Max Mustermann");
  vi.mocked(getPersons).mockResolvedValue([erika, max]);
  expect(screen.getByRole("dialog")).toHaveTextContent("sofort angelegt");
  await user.click(screen.getByRole("button", { name: "Anlegen" }));
  expect(await screen.findByRole("checkbox", { name: "Max Mustermann" })).toBeChecked();
});

it("schickt keine angekreuzte Person mit, die es nicht mehr gibt", async () => {
  // Max wurde inzwischen woanders gelöscht, die Frage nennt ihn noch
  vi.mocked(getPersons).mockResolvedValue([erika, paul]);
  vi.mocked(setDocumentPerson).mockResolvedValue({ ...family, status: "zugeordnet", persons: [erika] });
  const user = show(<PersonPicker link={family} />);
  await screen.findByRole("checkbox", { name: "Paul Beispiel" });
  expect(screen.queryByRole("checkbox", { name: "Max Mustermann" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "Zuordnen" }));
  expect(setDocumentPerson).toHaveBeenCalledWith(7, { person_ids: [1] });
});

it("entfernt und ergänzt Personen am Dokument einzeln", async () => {
  vi.mocked(getPersons).mockResolvedValue([erika, max, paul]);
  const link: DocumentPerson = { ...family, status: "zugeordnet", persons: [erika, max], needs_review: false };
  vi.mocked(setDocumentPerson).mockResolvedValue(link);
  const user = show(<PersonPicker link={link} />);
  await user.click(await screen.findByRole("button", { name: "Max Mustermann entfernen" }));
  expect(setDocumentPerson).toHaveBeenLastCalledWith(7, { person_ids: [1] });

  await waitFor(() => expect(screen.getByRole("combobox")).toBeEnabled());
  await user.click(screen.getByRole("combobox"));
  expect(screen.queryByRole("option", { name: "Erika Mustermann" })).not.toBeInTheDocument();
  await user.click(screen.getByRole("option", { name: "Paul Beispiel" }));
  expect(setDocumentPerson).toHaveBeenLastCalledWith(7, { person_ids: [1, 2, 3] });
});
