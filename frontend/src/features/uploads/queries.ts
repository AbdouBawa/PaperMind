/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useQuery } from "@tanstack/react-query";
import { getUploadConfig, getUploads } from "./api";
import { isRecentlyBusy } from "./polling";

const queryKeys = {
  uploadConfig: ["upload-config"] as const,
  uploads: (limit: number) => ["uploads", limit] as const,
};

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
