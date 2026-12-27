import { ApiError, BACKEND_DOWN_MESSAGE, api, errorFromBody, toQuery } from "./client";
import type {
  DocumentItem,
  DocumentPage,
  DocumentQuery,
  DocumentTypeList,
  Health,
  Stats,
  Task,
  TaskChanges,
  TaskInput,
  TaskStatus,
  Upload,
  UploadConfig,
  ChatAnswer,
  ModelChoice,
  SearchResult,
  ReviewItem,
} from "./types";

// ---------------------------------------------------------------- Allgemein

export const getHealth = () => api<Health>("/health");
export const getStats = () => api<Stats>("/stats");
export const getDocumentTypes = () => api<DocumentTypeList>("/document-types");

// ------------------------------------------------------------------ Uploads

export const getUploadConfig = () => api<UploadConfig>("/uploads/config");
export const getUploads = (limit = 20) => api<Upload[]>(`/uploads${toQuery({ limit })}`);
export const getUpload = (id: number) => api<Upload>(`/uploads/${id}`);

/**
 * Lädt eine Datei hoch und meldet den Fortschritt (0 bis 1).
 * XMLHttpRequest statt fetch, weil fetch keinen Upload-Fortschritt liefert.
 */
export function uploadFile(file: File, documentType: string, onProgress: (fraction: number) => void): Promise<Upload> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("file", file, file.name);
    form.append("document_type", documentType);

    const request = new XMLHttpRequest();
    request.open("POST", "/api/uploads");
    request.setRequestHeader("Accept", "application/json");
    request.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    });
    request.addEventListener("error", () => reject(new ApiError(BACKEND_DOWN_MESSAGE, 0, "backend_unreachable")));
    request.addEventListener("load", () => {
      let body: unknown = null;
      try {
        body = JSON.parse(request.responseText);
      } catch {
        // keine JSON-Antwort, wird unten als Fehler behandelt
      }
      if (request.status >= 200 && request.status < 300 && body) {
        resolve(body as Upload);
      } else {
        reject(errorFromBody(body, request.status));
      }
    });
    request.send(form);
  });
}

// ---------------------------------------------------------------- Dokumente

export const getDocuments = (query: DocumentQuery) => api<DocumentPage>(`/documents${toQuery(query)}`);
export const getDocument = (id: number) => api<DocumentItem>(`/documents/${id}`);
export const updateDocument = (id: number, changes: { title?: string; document_type?: string | null }) =>
  api<DocumentItem>(`/documents/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const documentFileUrl = (id: number) => `/api/documents/${id}/file`;
export const documentDownloadUrl = (id: number) => `/api/documents/${id}/file?download=true`;
export const documentThumbUrl = (id: number) => `/api/documents/${id}/thumb`;

// ----------------------------------------------------------------- Aufgaben

export interface TaskFilter {
  status?: TaskStatus;
  due_before?: string;
  doc_id?: number;
}

export const getTasks = (filter: TaskFilter = {}) => api<Task[]>(`/tasks${toQuery(filter)}`);
export const createTask = (input: TaskInput) => api<Task>("/tasks", { method: "POST", body: JSON.stringify(input) });
export const updateTask = (id: number, changes: TaskChanges) =>
  api<Task>(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(changes) });
export const deleteTask = (id: number) => api<void>(`/tasks/${id}`, { method: "DELETE" });

// ------------------------------------------------------------ Suche und Chat

export const searchDocuments = (q: string, limit = 10) => api<SearchResult>(`/search${toQuery({ q, limit })}`);
export const getReview = (limit = 20) => api<ReviewItem[]>(`/review${toQuery({ limit })}`);
export const askDocuments = (question: string) =>
  api<ChatAnswer>("/chat", { method: "POST", body: JSON.stringify({ question }) });

export const getModels = () => api<ModelChoice>("/models");
export const setModel = (model: string) =>
  api<ModelChoice>("/models", { method: "PUT", body: JSON.stringify({ model }) });
export const ejectModels = () => api<ModelChoice>("/models/eject", { method: "POST" });
