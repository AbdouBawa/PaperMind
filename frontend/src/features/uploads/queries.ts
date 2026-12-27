/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { getUploadConfig, getUploads, retryUpload } from "./api";
import { isRecentlyBusy, noteRestart } from "./polling";

const queryKeys = {
  uploadConfig: ["upload-config"] as const,
  uploads: (limit: number) => ["uploads", limit] as const,
};

export const useUploadConfig = () =>
  useQuery({ queryKey: queryKeys.uploadConfig, queryFn: getUploadConfig, staleTime: 5 * 60_000 });

/** Letzte Uploads. Solange etwas läuft, wird schnell nachgefragt, sonst im Abstand ``idleMs`` oder gar nicht. */
export function useUploads(limit = 5, idleMs: number | false = false) {
  const client = useQueryClient();
  const uploads = useQuery({
    queryKey: queryKeys.uploads(limit),
    queryFn: () => getUploads(limit),
    // Aus dem Scan-Ordner kommt Neues ohne Zutun dieser Seite
    refetchOnWindowFocus: true,
    refetchInterval: (query) => {
      // Höchstens wenige Fehlversuche in Folge, und hängende alte Uploads gelten nicht als laufend
      if (query.state.fetchFailureCount >= 3) return false;
      return query.state.data?.some((upload) => isRecentlyBusy(upload, Date.now())) ? 2500 : idleMs;
    },
  });
  // Wird unterwegs eine Auswertung fertig oder wartet ein Stapel, sind Aufgaben, Termine, Prüfliste und Kennzahlen veraltet
  const done = uploads.data
    ?.filter((upload) => upload.extract_status === "fertig" || upload.status === "trennung_offen")
    .map((upload) => upload.id)
    .join();
  const before = useRef(done);
  useEffect(() => {
    if (before.current !== undefined && before.current !== done) {
      for (const key of ["tasks", "calendar-events", "review", "stacks", "stats"])
        void client.invalidateQueries({ queryKey: [key] });
    }
    before.current = done;
  }, [client, done]);
  return uploads;
}

export function useRetryUpload() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: retryUpload,
    onSuccess: (_, uploadId) => {
      noteRestart(uploadId, Date.now());
      return queryClient.invalidateQueries({ queryKey: ["uploads"] });
    },
  });
}
