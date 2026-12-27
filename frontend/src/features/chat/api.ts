/** Aufrufe ans Backend. */

import { api, toQuery } from "@/lib/apiClient";
import type { ChatAnswer, ModelChoice, SearchResult } from "./types";

export const searchDocuments = (q: string, limit = 10) => api<SearchResult>(`/search${toQuery({ q, limit })}`);

export const askDocuments = (question: string) =>
  api<ChatAnswer>("/chat", { method: "POST", body: JSON.stringify({ question }) });

export const getModels = () => api<ModelChoice>("/models");

export const setModel = (model: string) =>
  api<ModelChoice>("/models", { method: "PUT", body: JSON.stringify({ model }) });

export const ejectModels = () => api<ModelChoice>("/models/eject", { method: "POST" });
