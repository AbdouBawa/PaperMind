/** Serverdaten über TanStack Query: ein Ort für Schlüssel, Abrufe und Änderungen. */

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  type TaskFilter,
  createTask,
  deleteTask,
  getDocument,
  getDocumentTypes,
  ejectModels,
  getDocuments,
  getHealth,
  getModels,
  getReview,
  getStats,
  getTasks,
  getUploadConfig,
  getUploads,
  setModel,
  updateDocument,
  updateTask,
} from "../api/endpoints";
import type { DocumentQuery, TaskChanges, TaskInput } from "../api/types";
import { isRecentlyBusy } from "../lib/polling";

export const queryKeys = {
  health: ["health"] as const,
  stats: ["stats"] as const,
  documentTypes: ["document-types"] as const,
  uploadConfig: ["upload-config"] as const,
  uploads: (limit: number) => ["uploads", limit] as const,
  documents: (query: DocumentQuery) => ["documents", "list", query] as const,
  document: (id: number) => ["documents", "detail", id] as const,
  tasks: (filter: TaskFilter) => ["tasks", filter] as const,
  review: ["review"] as const,
  models: ["models"] as const,
};

export const useHealth = () =>
  useQuery({ queryKey: queryKeys.health, queryFn: getHealth, refetchInterval: 30_000, retry: false });

/** Von der KI ausgewertete Uploads für die Prüfansicht. */
export const useReview = () => useQuery({ queryKey: queryKeys.review, queryFn: () => getReview() });

export const useStats = () => useQuery({ queryKey: queryKeys.stats, queryFn: getStats });

// Typen und Upload-Grenzen ändern sich im laufenden Betrieb praktisch nie
export const useDocumentTypes = () =>
  useQuery({ queryKey: queryKeys.documentTypes, queryFn: getDocumentTypes, staleTime: 5 * 60_000 });

export const useUploadConfig = () =>
  useQuery({ queryKey: queryKeys.uploadConfig, queryFn: getUploadConfig, staleTime: 5 * 60_000 });

/** Letzte Uploads. Solange Import, Lesen oder Auswerten laufen, wird regelmäßig nachgefragt. */
export const useUploads = (limit = 5) =>
  useQuery({
    queryKey: queryKeys.uploads(limit),
    queryFn: () => getUploads(limit),
    refetchInterval: (query) =>
      // Höchstens wenige Fehlversuche in Folge, und hängende alte Uploads lösen kein Nachfragen aus
      query.state.fetchFailureCount < 3 && query.state.data?.some((upload) => isRecentlyBusy(upload, Date.now()))
        ? 2500
        : false,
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

/** Geladene Sprachmodelle in LM Studio und das gewählte (für Chat und Auswertung). */
export const useModels = () => useQuery({ queryKey: queryKeys.models, queryFn: getModels, retry: false });

export function useEjectModels() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: ejectModels,
    onSuccess: (choice) => client.setQueryData(queryKeys.models, choice),
  });
}

export function useSetModel() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: setModel,
    onSuccess: (choice) => client.setQueryData(queryKeys.models, choice),
  });
}
