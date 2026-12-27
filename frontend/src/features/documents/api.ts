/** Aufrufe ans Backend. */

import { api, toQuery } from "@/lib/apiClient";
import type { DocumentItem, DocumentPage, DocumentQuery, DocumentTypeList, Sender } from "./types";

export const getDocumentTypes = () => api<DocumentTypeList>("/document-types");

export const getDocuments = (query: DocumentQuery) => api<DocumentPage>(`/documents${toQuery(query)}`);

export const getSenders = () => api<Sender[]>("/documents/senders");

export const getDocument = (id: number) => api<DocumentItem>(`/documents/${id}`);

export const updateDocument = (id: number, changes: { title?: string; document_type?: string | null }) =>
  api<DocumentItem>(`/documents/${id}`, { method: "PATCH", body: JSON.stringify(changes) });

export const documentFileUrl = (id: number) => `/api/documents/${id}/file`;

export const documentDownloadUrl = (id: number) => `/api/documents/${id}/file?download=true`;

export const documentThumbUrl = (id: number) => `/api/documents/${id}/thumb`;
