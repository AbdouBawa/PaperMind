import { describe, expect, it } from "vitest";
import type { Upload } from "./types";
import { BUSY_MAX_AGE_MS, POLL_MAX_FAILURES, POLL_STALL_MS, isRecentlyBusy, keepPolling, noteRestart } from "./polling";

function upload(changes: Partial<Upload> = {}): Upload {
  return {
    id: 1,
    filename: "a.pdf",
    chosen_type: "Rechnung",
    ai_type: null,
    status: "fertig",
    error_text: null,
    paperless_task_id: null,
    paperless_doc_id: 5,
    created_at: "2026-12-14T10:00:00Z",
    read_status: "fertig",
    read_error: null,
    read_pages: 1,
    read_seconds: 10,
    extract_status: "laeuft",
    extract_error: null,
    extract_seconds: null,
    ...changes,
  };
}

describe("Grenzen fürs Nachfragen", () => {
  it("hört auf, wenn sich der Stand lange nicht ändert oder das Backend wiederholt nicht antwortet", () => {
    expect(keepPolling({ lastChangeAt: 0, failures: 0 }, POLL_STALL_MS - 1)).toBe(true);
    expect(keepPolling({ lastChangeAt: 0, failures: 0 }, POLL_STALL_MS)).toBe(false);
    expect(keepPolling({ lastChangeAt: 0, failures: POLL_MAX_FAILURES }, 1)).toBe(false);
  });

  it("zählt nur junge Uploads als beschäftigt", () => {
    const created = Date.parse("2026-12-14T10:00:00Z");
    expect(isRecentlyBusy(upload(), created + 60_000)).toBe(true);
    expect(isRecentlyBusy(upload(), created + BUSY_MAX_AGE_MS)).toBe(false);
    expect(isRecentlyBusy(upload({ extract_status: "fertig" }), created + 60_000)).toBe(false);
    noteRestart(1, created + 2 * BUSY_MAX_AGE_MS);
    expect(isRecentlyBusy(upload(), created + 2 * BUSY_MAX_AGE_MS + 60_000)).toBe(true);
  });
});
