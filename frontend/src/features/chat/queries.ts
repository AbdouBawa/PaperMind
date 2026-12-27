/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ejectModels, getModels, setModel } from "./api";

const queryKeys = {
  models: ["models"] as const,
};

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
