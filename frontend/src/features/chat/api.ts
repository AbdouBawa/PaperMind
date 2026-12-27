/** Aufrufe ans Backend. */

import { api, apiLines, toQuery } from "@/lib/apiClient";
import type { ChatDocument, ChatEvent, ChatRequest, ModelChoice, SearchResult } from "./types";

export const searchDocuments = (q: string, limit = 10) => api<SearchResult>(`/search${toQuery({ q, limit })}`);

/** Antwort als Folge von Ereignissen, das letzte ist `done` oder `error`. */
export const streamAnswer = (request: ChatRequest, signal: AbortSignal) =>
  apiLines<ChatEvent>("/chat/stream", { method: "POST", body: JSON.stringify(request), signal });

export const getChatDocument = (uploadId: number) => api<ChatDocument>(`/chat/documents/${uploadId}`);

/** Hakt eine Aufgabe ab, nachdem der Mensch den Vorschlag bestätigt hat. Der Chat selbst kann das nicht. */
export const completeTask = (id: number) =>
  api<unknown>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify({ status: "erledigt" }) });

export const getModels = () => api<ModelChoice>("/models");

export const setModel = (model: string) =>
  api<ModelChoice>("/models", { method: "PUT", body: JSON.stringify({ model }) });

/** Startet LM Studio auf dem Rechner des Backends. */
export const startModels = () => api<ModelChoice>("/models/start", { method: "POST" });

export const ejectModels = () => api<ModelChoice>("/models/eject", { method: "POST" });
