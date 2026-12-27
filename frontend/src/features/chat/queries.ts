/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { skipToken, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { statsKey } from "@/lib/queryKeys";
import { completeTask, ejectModels, getChatDocument, getModels, searchDocuments, setModel, startModels } from "./api";

const queryKeys = {
  models: ["models"] as const,
  search: (query: string) => ["search", query] as const,
  document: (uploadId: number | null) => ["chat-document", uploadId] as const,
};

export const useSearch = (query: string) =>
  useQuery({ queryKey: queryKeys.search(query), queryFn: () => searchDocuments(query), retry: false });

/** Geladene Sprachmodelle in LM Studio und das gewählte (für Chat und Auswertung). */
export const useModels = () => useQuery({ queryKey: queryKeys.models, queryFn: getModels, retry: false });

export function useStartModels() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: startModels,
    onSuccess: (choice) => {
      client.setQueryData(queryKeys.models, choice);
      // Die Kopfzeile zeigt, ob die KI läuft
      void client.invalidateQueries({ queryKey: ["health"] });
    },
  });
}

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

/** Das Dokument, auf das der Chat beschränkt ist. */
export const useChatDocument = (uploadId: number | null) =>
  useQuery({
    queryKey: queryKeys.document(uploadId),
    queryFn: uploadId === null ? skipToken : () => getChatDocument(uploadId),
    retry: false,
  });

export function useCompleteTask() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: completeTask,
    onSuccess: () => {
      // Dieselben Listen wie nach dem Abhaken in der Übersicht
      void client.invalidateQueries({ queryKey: ["tasks"] });
      void client.invalidateQueries({ queryKey: statsKey });
      void client.invalidateQueries({ queryKey: ["review"] });
    },
  });
}
