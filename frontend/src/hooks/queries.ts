/** Serverdaten über TanStack Query: ein Ort für Schlüssel, Abrufe und Änderungen. */

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  type TaskFilter,
  createTask,
  deleteTask,
  getDocument,
  getDocumentTypes,
  getDocuments,
  getHealth,
  getStats,
  getTasks,
  getUploadConfig,
  getUploads,
  updateDocument,
  updateTask,
} from "../api/endpoints";
import type { DocumentQuery, TaskChanges, TaskInput } from "../api/types";

export const queryKeys = {
  health: ["health"] as const,
  stats: ["stats"] as const,
  documentTypes: ["document-types"] as const,
  uploadConfig: ["upload-config"] as const,
  uploads: (limit: number) => ["uploads", limit] as const,
  documents: (query: DocumentQuery) => ["documents", "list", query] as const,
  document: (id: number) => ["documents", "detail", id] as const,
  tasks: (filter: TaskFilter) => ["tasks", filter] as const,
};

export const useHealth = () =>
  useQuery({ queryKey: queryKeys.health, queryFn: getHealth, refetchInterval: 30_000, retry: false });

export const useStats = () => useQuery({ queryKey: queryKeys.stats, queryFn: getStats });

// Typen und Upload-Grenzen ändern sich im laufenden Betrieb praktisch nie
export const useDocumentTypes = () =>
  useQuery({ queryKey: queryKeys.documentTypes, queryFn: getDocumentTypes, staleTime: 5 * 60_000 });

export const useUploadConfig = () =>
  useQuery({ queryKey: queryKeys.uploadConfig, queryFn: getUploadConfig, staleTime: 5 * 60_000 });

/** Letzte Uploads. Solange noch Importe laufen, wird regelmäßig nachgefragt. */
export const useUploads = (limit = 5) =>
  useQuery({
    queryKey: queryKeys.uploads(limit),
    queryFn: () => getUploads(limit),
    refetchInterval: (query) =>
      query.state.data?.some((upload) => upload.status === "wird_verarbeitet") ? 2500 : false,
  });

export const useDocuments = (query: DocumentQuery) =>
  useQuery({
    queryKey: queryKeys.documents(query),
    queryFn: () => getDocuments(query),
    // Beim Blättern bleibt die alte Seite sichtbar, bis die neue da ist
    placeholderData: keepPreviousData,
  });

export const useDocument = (id: number) =>
  useQuery({ queryKey: queryKeys.document(id), queryFn: () => getDocument(id), retry: false });

export function useUpdateDocument(id: number) {
  const client = useQueryClient();
  return useMutation({
    mutationFn: (changes: { title?: string; document_type?: string | null }) => updateDocument(id, changes),
    onSuccess: (document) => {
      client.setQueryData(queryKeys.document(id), document);
      void client.invalidateQueries({ queryKey: ["documents", "list"] });
    },
  });
}

export const useTasks = (filter: TaskFilter = {}) =>
  useQuery({ queryKey: queryKeys.tasks(filter), queryFn: () => getTasks(filter) });

/** Nach jeder Änderung an Aufgaben sind Listen und Kennzahlen veraltet. */
function useInvalidateTasks() {
  const client = useQueryClient();
  return () => {
    void client.invalidateQueries({ queryKey: ["tasks"] });
    void client.invalidateQueries({ queryKey: queryKeys.stats });
  };
}

export function useCreateTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({ mutationFn: (input: TaskInput) => createTask(input), onSuccess: invalidate });
}

export function useUpdateTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({
    mutationFn: ({ id, changes }: { id: number; changes: TaskChanges }) => updateTask(id, changes),
    onSuccess: invalidate,
  });
}

export function useDeleteTask() {
  const invalidate = useInvalidateTasks();
  return useMutation({ mutationFn: (id: number) => deleteTask(id), onSuccess: invalidate });
}
