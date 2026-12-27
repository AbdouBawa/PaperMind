import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { getScans, retryScan } from "@/features/scans/api";
import type { ScanOverview } from "@/features/scans/types";
import { getUploads, retryUpload } from "@/features/uploads/api";
import type { Upload } from "@/features/uploads/types";
import { RecentUploads } from "./RecentUploads";

vi.mock("@/features/scans/api");
vi.mock("@/features/uploads/api");

const SCANS: ScanOverview = { enabled: true, problem: null, pending: 0, notices: [] };

function upload(changes: Partial<Upload> = {}): Upload {
  return {
    id: 1,
    filename: "brief.pdf",
    chosen_type: null,
    ai_type: "Rechnung",
    status: "fertig",
    error_text: null,
    paperless_task_id: "a",
    paperless_doc_id: 9,
    created_at: new Date().toISOString(),
    read_status: "fertig",
    read_error: null,
    read_pages: 1,
    read_seconds: 10,
    extract_status: "fertig",
    extract_error: null,
    extract_seconds: 5,
    ...changes,
  };
}

const tick = (ms = 10) => act(() => vi.advanceTimersByTimeAsync(ms));

async function show(uploads: Upload[], scans: Partial<ScanOverview> = {}) {
  vi.mocked(getUploads).mockResolvedValue(uploads);
  vi.mocked(getScans).mockResolvedValue({ ...SCANS, ...scans });
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <RecentUploads />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await tick();
}

beforeEach(() => {
  vi.useFakeTimers();
});

afterEach(() => {
  vi.useRealTimers();
  vi.resetAllMocks();
});

it("zeigt, worauf ein Dokument wartet, und den Typ der KI bei einem fertigen", async () => {
  await show([
    upload({
      id: 1,
      filename: "a.pdf",
      status: "hochgeladen",
      error_text: "Paperless ist aus.",
      paperless_doc_id: null,
    }),
    upload({ id: 2, filename: "b.pdf", read_status: "wartet", read_error: "LM Studio ist aus.", extract_status: null }),
    upload({ id: 3, filename: "c.pdf" }),
  ]);
  const working = within(screen.getByRole("region", { name: "In Arbeit" }));
  expect(working.getByText("wartet auf Paperless")).toBeInTheDocument();
  expect(working.getByText("wartet auf LM Studio")).toBeInTheDocument();
  const arrived = within(screen.getByRole("region", { name: "Neu angekommen" }));
  expect(arrived.getByText("fertig")).toBeInTheDocument();
  expect(arrived.getByText(/Rechnung/)).toBeInTheDocument();
});

it("bietet bei einem Fehler „Erneut versuchen“ mit Grund an", async () => {
  vi.mocked(retryUpload).mockResolvedValue(upload());
  await show([upload({ read_status: "fehler", read_error: "Kein Text erkannt.", extract_status: null })]);
  expect(screen.getByText("Kein Text erkannt.")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Erneut versuchen" }));
  await tick();
  expect(vi.mocked(retryUpload).mock.calls[0]?.[0]).toBe(1);
});

it("meldet aussortierte und schon vorhandene Scans", async () => {
  vi.mocked(retryScan).mockResolvedValue({ ...SCANS, pending: 1 });
  const created_at = new Date().toISOString();
  await show([], {
    notices: [
      { id: 5, filename: "x.pdf", kind: "fehler", text: "Die PDF ist beschädigt.", paperless_doc_id: null, created_at },
      { id: 6, filename: "y.pdf", kind: "vorhanden", text: "Schon vorhanden.", paperless_doc_id: 9, created_at },
    ],
  });
  expect(screen.getByRole("link", { name: "Dokument öffnen" })).toHaveAttribute("href", "/dokumente/9");
  fireEvent.click(screen.getByRole("button", { name: "Erneut versuchen" }));
  await tick();
  expect(vi.mocked(retryScan).mock.calls[0]?.[0]).toBe(5);
  expect(screen.getByText("1 Datei im Scan-Ordner wird geprüft")).toBeInTheDocument();
});

const calls = () => vi.mocked(getScans).mock.calls.length + vi.mocked(getUploads).mock.calls.length;

it("fragt im Leerlauf nur nach, wenn ein Scan-Ordner überwacht wird, und dann gemächlich", async () => {
  await show([upload()], { enabled: false });
  const before = calls();
  await tick(30_000);
  expect(calls()).toBe(before);
});

it("zeigt einen neuen Scan auf der offenen Seite ohne Neuladen", async () => {
  await show([]);
  vi.mocked(getUploads).mockResolvedValue([upload({ filename: "neu.pdf" })]);
  await tick(10_000);
  expect(screen.getByText("neu.pdf")).toBeInTheDocument();
});
