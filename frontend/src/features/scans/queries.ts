/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getScans, retryScan } from "./api";

/** Abstand im Leerlauf: Scans kommen ohne Zutun der Seite an. */
export const SCAN_IDLE_MS = 10_000;
const scansKey = ["scans"] as const;

/** Stand des Scan-Ordners. Liegt dort etwas, wird schnell nachgefragt, sonst gemächlich, damit Neues auffällt. */
export const useScans = () =>
  useQuery({
    queryKey: scansKey,
    queryFn: getScans,
    refetchOnWindowFocus: true,
    refetchInterval: (query) => {
      const scans = query.state.data;
      if (query.state.fetchFailureCount >= 3 || !scans?.enabled) return false;
      return scans.pending > 0 ? 2500 : SCAN_IDLE_MS;
    },
  });

export function useRetryScan() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: retryScan,
    onSuccess: (overview) => queryClient.setQueryData(scansKey, overview),
  });
}
