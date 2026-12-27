/** Zustand von Backend, Paperless und KI für die Anzeige im Kopf. */

import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/apiClient";

export interface Health {
  status: string;
  paperless: { reachable: boolean; version: string | null; detail: string | null };
  /** LM Studio */
  ai: { reachable: boolean };
}

export const getHealth = () => api<Health>("/health");

const queryKeys = {
  health: ["health"] as const,
};

export const useHealth = () =>
  useQuery({ queryKey: queryKeys.health, queryFn: getHealth, refetchInterval: 30_000, retry: false });
