import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { getDocumentTypes } from "@/features/documents/api";
import { getUpload, getUploadConfig, uploadFile } from "./api";
import type { Upload } from "./types";
import { POLL_MAX_FAILURES } from "./polling";
import { UploadPage } from "./UploadPage";

vi.mock("./api");
vi.mock("@/features/documents/api");

const UPLOAD: Upload = {
  id: 7,
  filename: "brief.pdf",
  chosen_type: null,
  ai_type: null,
  status: "wird_verarbeitet",
  error_text: null,
  paperless_task_id: "a",
  paperless_doc_id: null,
  created_at: "2026-12-27T10:00:00Z",
  read_status: "wartet",
  read_error: null,
  read_pages: null,
  read_seconds: null,
  extract_status: null,
  extract_error: null,
  extract_seconds: null,
};

const tick = (ms = 1500) => act(() => vi.advanceTimersByTimeAsync(ms));

beforeEach(async () => {
  vi.useFakeTimers();
  vi.mocked(getDocumentTypes).mockResolvedValue({
    default_type: "Sonstiges",
    types: [{ name: "Sonstiges", paperless_id: 1 }],
  });
  vi.mocked(getUploadConfig).mockResolvedValue({ max_upload_mb: 1, allowed_extensions: [".pdf"] });
  vi.mocked(uploadFile).mockResolvedValue(UPLOAD);
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <UploadPage />
      </MemoryRouter>
    </QueryClientProvider>,
  );
  await tick(10);
  fireEvent.change(screen.getByLabelText("Dateien auswählen"), { target: { files: [new File(["x"], "brief.pdf")] } });
  await tick(10);
  fireEvent.click(screen.getByRole("button", { name: /hochladen/i }));
  await tick(10);
});

afterEach(() => {
  vi.useRealTimers();
  vi.resetAllMocks();
});

it("fragt nach, bis das Dokument ausgewertet ist, und hört dann auf", async () => {
  vi.mocked(getUpload)
    .mockResolvedValueOnce({ ...UPLOAD, status: "fertig", paperless_doc_id: 9, read_status: "liest" })
    .mockResolvedValueOnce({
      ...UPLOAD,
      status: "fertig",
      paperless_doc_id: 9,
      read_status: "fertig",
      read_seconds: 12,
    })
    .mockResolvedValue({
      ...UPLOAD,
      status: "fertig",
      paperless_doc_id: 9,
      read_status: "fertig",
      read_seconds: 12,
      extract_status: "fertig",
    });
  await tick();
  expect(screen.getByText(/wird gelesen/i)).toBeInTheDocument();
  await tick();
  expect(screen.getByText(/durchsuchbar/i)).toBeInTheDocument();
  const calls = vi.mocked(getUpload).mock.calls.length;
  await tick(10_000);
  expect(vi.mocked(getUpload).mock.calls).toHaveLength(calls);
});

it("fragt nach einem Ausfall weiter, aber nicht endlos", async () => {
  vi.mocked(getUpload).mockRejectedValue(new Error("weg"));
  await tick(1500 * (POLL_MAX_FAILURES + 10));
  expect(getUpload).toHaveBeenCalledTimes(POLL_MAX_FAILURES);
});
