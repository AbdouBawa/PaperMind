/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { Stack } from "./types";

interface Created {
  upload_ids: number[];
}

export const getStacks = () => api<Stack[]>("/stacks");

export const getStack = (uploadId: number) => api<Stack>(`/stacks/${uploadId}`);

export const splitStack = (uploadId: number, starts: number[]) =>
  api<Created>(`/stacks/${uploadId}/split`, { method: "POST", body: JSON.stringify({ starts }) });

export const mergeDocuments = (uploadId: number, withUploadId: number) =>
  api<Created>(`/stacks/${uploadId}/merge`, { method: "POST", body: JSON.stringify({ with_upload_id: withUploadId }) });

export const pageImageUrl = (uploadId: number, page: number) => `/api/stacks/${uploadId}/pages/${page}`;
