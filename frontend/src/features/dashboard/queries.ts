/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useQuery } from "@tanstack/react-query";
import { statsKey } from "@/lib/queryKeys";
import { getStats } from "./api";

export const useStats = () => useQuery({ queryKey: statsKey, queryFn: getStats });
