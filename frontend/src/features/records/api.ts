/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { DocumentRecord } from "./types";

export const getRecord = (uploadId: number) => api<DocumentRecord>(`/uploads/${uploadId}/record`);

/** `null` verwirft die Angabe. */
export const decideField = (uploadId: number, key: string, value: string | null) =>
  api<DocumentRecord>(`/uploads/${uploadId}/fields/${key}`, { method: "PUT", body: JSON.stringify({ value }) });

/** Übernimmt die gezeigten Vorschläge auf einmal. */
export const acceptProposals = (uploadId: number, values: Record<string, string>) =>
  api<DocumentRecord>(`/uploads/${uploadId}/accept`, { method: "POST", body: JSON.stringify({ values }) });

export const confirmRecord = (uploadId: number) =>
  api<DocumentRecord>(`/uploads/${uploadId}/confirm`, { method: "POST" });

export const undoChange = (changeId: number) => api<DocumentRecord>(`/changes/${changeId}/undo`, { method: "POST" });
