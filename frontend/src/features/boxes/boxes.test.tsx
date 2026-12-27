import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import { createBox, deleteBox, getBoxes, getPlace, setBoxActive, setPlace } from "./api";
import { BoxList } from "./components/BoxList";
import { DocumentPlace } from "./components/DocumentPlace";

vi.mock("./api");

const NONE = { text: null, box: null, first_sheet: null, last_sheet: null };

function show(children: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(<QueryClientProvider client={client}>{children}</QueryClientProvider>);
}

beforeEach(() => {
  vi.mocked(getBoxes).mockResolvedValue([
    { number: 1, active: false, last_sheet: 90, documents: 31 },
    { number: 2, active: true, last_sheet: 0, documents: 0 },
  ]);
});

it("zeigt die Kisten, legt eine neue an und füllt eine andere weiter", async () => {
  vi.mocked(createBox).mockResolvedValue({ number: 3, active: true, last_sheet: 0, documents: 0 });
  const user = userEvent.setup();
  show(<BoxList />);
  expect(await screen.findByText("90 Blätter · 31 Dokumente")).toBeInTheDocument();
  await user.click(screen.getByRole("combobox"));
  await user.click(screen.getByRole("option", { name: "Kiste 1" }));
  await waitFor(() => expect(setBoxActive).toHaveBeenCalledWith(1, true));
  fireEvent.click(screen.getByRole("button", { name: "Neue Kiste" }));
  await waitFor(() => expect(createBox).toHaveBeenCalled());
});

it("löscht eine Kiste nach Rückfrage und sagt, was mit den Dokumenten passiert", async () => {
  vi.mocked(deleteBox).mockResolvedValue(undefined);
  show(<BoxList />);
  fireEvent.click(await screen.findByRole("button", { name: "Kiste 1 löschen" }));
  expect(screen.getByText(/31 Dokumente liegen in dieser Kiste/)).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Löschen" }));
  await waitFor(() => expect(deleteBox).toHaveBeenCalledWith(1, true));
});

it("trägt einen Ablageort von Hand ein, ein Blatt genügt", async () => {
  vi.mocked(getPlace).mockResolvedValue(NONE);
  vi.mocked(setPlace).mockResolvedValue({ text: "Kiste 2, Blatt 14", box: 2, first_sheet: 14, last_sheet: 14 });
  show(<DocumentPlace uploadId={7} />);
  expect(await screen.findByText("kein Ablageort")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Ablageort ändern" }));
  // Vorgeschlagen wird die aktive Kiste
  expect(await screen.findByLabelText("Kiste")).toHaveValue(2);
  fireEvent.change(screen.getByLabelText("Von Blatt"), { target: { value: "14" } });
  fireEvent.click(screen.getByRole("button", { name: "Speichern" }));
  await waitFor(() => expect(setPlace).toHaveBeenCalledWith(7, { box: 2, first_sheet: 14, last_sheet: 14 }));
});

it("entfernt den Ablageort", async () => {
  vi.mocked(getPlace).mockResolvedValue({ text: "Kiste 1, Blatt 3", box: 1, first_sheet: 3, last_sheet: 3 });
  vi.mocked(setPlace).mockResolvedValue(NONE);
  show(<DocumentPlace uploadId={7} />);
  fireEvent.click(await screen.findByRole("button", { name: "Ablageort ändern" }));
  fireEvent.click(await screen.findByRole("button", { name: "Entfernen" }));
  await waitFor(() => expect(setPlace).toHaveBeenCalledWith(7, { box: null }));
});
