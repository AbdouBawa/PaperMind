import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, expect, test, vi } from "vitest";
import * as api from "./api";
import { DocumentPages } from "./components/DocumentPages";
import { WaitingStacks } from "./components/WaitingStacks";
import { countDocuments, toGroups } from "./groups";
import type { Stack } from "./types";

vi.mock("./api", async (original) => ({
  ...(await original<typeof api>()),
  getStacks: vi.fn(),
  getStack: vi.fn(),
  splitStack: vi.fn(),
  mergeDocuments: vi.fn(),
}));

const STACK: Stack = {
  upload_id: 7,
  filename: "stapel.pdf",
  status: "trennung_offen",
  pages: 4,
  blank: [2],
  starts: [
    { page: 3, new: true, sure: true, reason: "neuer Absender" },
    { page: 4, new: false, sure: false, reason: "Die KI ist unsicher." },
  ],
  next_id: 9,
  next_filename: "danach.pdf",
};

function show(children: ReactNode) {
  render(<QueryClientProvider client={new QueryClient()}>{children}</QueryClientProvider>);
}

beforeEach(() => {
  vi.mocked(api.splitStack).mockResolvedValue({ upload_ids: [8, 9] });
  vi.mocked(api.mergeDocuments).mockResolvedValue({ upload_ids: [10] });
});

test("ein Klick genügt, wenn alles ein Dokument ist", async () => {
  vi.mocked(api.getStacks).mockResolvedValue([STACK]);
  show(<WaitingStacks />);
  await userEvent.click(await screen.findByRole("button", { name: "Ein Dokument" }));
  expect(api.splitStack).toHaveBeenCalledWith(7, []);
});

test("mehrere: ein Kasten je Dokument, Maus und Tastatur ändern die Einteilung", async () => {
  vi.mocked(api.getStacks).mockResolvedValue([STACK]);
  show(<WaitingStacks />);
  await userEvent.click(await screen.findByRole("button", { name: "Mehrere Dokumente" }));
  // Vorschlag der KI: neues Dokument ab Seite 3
  const second = screen.getByRole("listitem", { name: "Dokument 2" });
  expect(within(second).getByText("Seite 3 bis 4")).toBeInTheDocument();
  expect(screen.getByText("Seite 2 · leer")).toBeInTheDocument();

  await userEvent.click(screen.getByRole("button", { name: "Gehört zum Dokument davor: Seite 3" }));
  expect(screen.getByRole("button", { name: "Als ein Dokument speichern" })).toBeInTheDocument();
  screen.getByRole("button", { name: "Hier beginnt ein neues: Seite 4" }).focus();
  await userEvent.keyboard("{Enter}");
  expect(screen.getByRole("button", { name: "Gehört zum Dokument davor: Seite 4" })).toHaveFocus();
  await userEvent.click(screen.getByRole("button", { name: "2 Dokumente anlegen" }));

  expect(api.splitStack).toHaveBeenCalledWith(7, [4]);
});

test("lauter leere Seiten ergeben kein eigenes Dokument", () => {
  expect(countDocuments(STACK, toGroups(4, new Set([2, 3])))).toBe(2);
});

test("abgelegtes Dokument: teilen erst mit Trennung, verbinden mit dem nächsten", async () => {
  vi.mocked(api.getStack).mockResolvedValue({ ...STACK, status: "fertig", starts: [] });
  const onReplaced = vi.fn();
  show(<DocumentPages uploadId={7} onReplaced={onReplaced} />);
  await userEvent.click(screen.getByRole("button", { name: "Teilen oder verbinden" }));
  expect(await screen.findByRole("button", { name: "Dokument teilen" })).toBeDisabled();

  await userEvent.click(screen.getByRole("button", { name: "Mit dem nächsten verbinden" }));

  expect(api.mergeDocuments).toHaveBeenCalledWith(7, 9);
  expect(onReplaced).toHaveBeenCalled();
});
