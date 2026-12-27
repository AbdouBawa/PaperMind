/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getScans, retryScan } from "./api";

const scansKey = ["scans"] as const;

/** Stand des Scan-Ordners. Nachgefragt wird nur, solange dort Dateien liegen, sonst beim Zurückkehren zum Fenster. */
export const useScans = () =>
  useQuery({
    queryKey: scansKey,
    queryFn: getScans,
    refetchOnWindowFocus: true,
    refetchInterval: (query) =>
      query.state.fetchFailureCount < 3 && (query.state.data?.pending ?? 0) > 0 ? 2500 : false,
  });

export function useRetryScan() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: retryScan,
    onSuccess: (overview) => queryClient.setQueryData(scansKey, overview),
  });
}
