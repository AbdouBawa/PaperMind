import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router-dom";
import { expect, it, vi } from "vitest";
import { deletePerson, getPersons, setDocumentPerson } from "@/features/persons/api";
import type { DocumentPerson } from "@/features/persons/types";
import { PersonList } from "./PersonList";
import { PersonQuestion } from "./PersonQuestion";

vi.mock("@/features/persons/api");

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
    person: null,
    read_name: "Frau E. Mustermann",
    candidates: [erika],
    needs_review: true,
  };
  vi.mocked(setDocumentPerson).mockResolvedValue({ ...link, status: "zugeordnet", person: erika });
  const user = show(<PersonQuestion link={link} />);
  await user.click(screen.getByRole("button", { name: "Ist Erika Mustermann" }));
  expect(setDocumentPerson).toHaveBeenCalledWith(7, { person_id: 1 });
});
