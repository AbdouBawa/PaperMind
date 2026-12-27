import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactNode } from "react";
import { beforeEach, expect, test, vi } from "vitest";
import * as api from "./api";
import { DocumentPages } from "./components/DocumentPages";
import { WaitingStacks } from "./components/WaitingStacks";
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

test("beginnt mit dem Vorschlag, Klick und Tastatur ändern die Trennung", async () => {
  vi.mocked(api.getStacks).mockResolvedValue([STACK]);
  show(<WaitingStacks />);
  const sure = await screen.findByRole("button", { name: "Vor Seite 3 trennen" });
  const unsure = screen.getByRole("button", { name: "Vor Seite 4 trennen, unsicher" });
  expect(sure).toHaveAttribute("aria-pressed", "true");
  expect(unsure).toHaveAttribute("aria-pressed", "false");
  expect(screen.getByText("Seite 2 · leer")).toBeInTheDocument();

  await userEvent.click(sure);
  unsure.focus();
  await userEvent.keyboard("{Enter}");
  expect(screen.getByText("Es entstehen 2 Dokumente.")).toBeInTheDocument();
  await userEvent.click(screen.getByRole("button", { name: "Übernehmen" }));

  expect(api.splitStack).toHaveBeenCalledWith(7, [4]);
});

test("abgelegtes Dokument: teilen erst mit Trennung, verbinden mit dem nächsten", async () => {
  vi.mocked(api.getStack).mockResolvedValue({ ...STACK, status: "fertig", starts: [] });
  const onReplaced = vi.fn();
  show(<DocumentPages uploadId={7} onReplaced={onReplaced} />);
  await userEvent.click(screen.getByRole("button", { name: "Teilen oder verbinden" }));
  expect(await screen.findByRole("button", { name: "Übernehmen" })).toBeDisabled();

  await userEvent.click(screen.getByRole("button", { name: "Mit dem nächsten verbinden" }));

  expect(api.mergeDocuments).toHaveBeenCalledWith(7, 9);
  expect(onReplaced).toHaveBeenCalled();
});
