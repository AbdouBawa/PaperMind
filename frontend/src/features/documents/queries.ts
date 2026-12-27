/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getDocument, getDocumentTypes, getDocuments, getSenders, updateDocument } from "./api";
import type { DocumentQuery } from "./types";

const queryKeys = {
  documentTypes: ["document-types"] as const,
  documents: (query: DocumentQuery) => ["documents", "list", query] as const,
  senders: ["documents", "senders"] as const,
  document: (id: number) => ["documents", "detail", id] as const,
};

// Typen und Upload-Grenzen ändern sich im laufenden Betrieb praktisch nie
export const useDocumentTypes = () =>
  useQuery({ queryKey: queryKeys.documentTypes, queryFn: getDocumentTypes, staleTime: 5 * 60_000 });

export const useDocuments = (query: DocumentQuery) =>
  useQuery({
    queryKey: queryKeys.documents(query),
    queryFn: () => getDocuments(query),
    // Beim Blättern bleibt die alte Seite sichtbar, bis die neue da ist
    placeholderData: keepPreviousData,
  });

/** Absender, zu denen es Dokumente gibt, für den Filter. */
export const useSenders = () => useQuery({ queryKey: queryKeys.senders, queryFn: getSenders, staleTime: 60_000 });

export const useDocument = (id: number) =>
  useQuery({ queryKey: queryKeys.document(id), queryFn: () => getDocument(id), retry: false });

export function useUpdateDocument(id: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (changes: { title?: string; document_type?: string | null }) => updateDocument(id, changes),
    onSuccess: (document) => {
      client.setQueryData(queryKeys.document(id), document);
      void client.invalidateQueries({ queryKey: ["documents", "list"] });
      // Titel und Typ stehen auch in den Angaben und im Verlauf
      void client.invalidateQueries({ queryKey: ["records"] });
    },
  });
}
