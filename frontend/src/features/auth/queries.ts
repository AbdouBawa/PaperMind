/** Stand der Anmeldung über TanStack Query. */

import { type QueryClient, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect } from "react";
import { onLoginRequired } from "@/lib/apiClient";
import { getAuthStatus, login, logout } from "./api";
import type { AuthStatus } from "./types";

const authKey = ["auth"] as const;

/** Setzt den neuen Stand und wirft alles andere weg: Nach dem Abmelden bleiben keine Dokumente im Speicher. */
function switchTo(client: QueryClient, status: AuthStatus) {
  client.setQueryData(authKey, status);
  client.removeQueries({ predicate: ({ queryKey }) => queryKey[0] !== authKey[0] });
}

export function useAuthStatus() {
  const client = useQueryClient();
  // Verlangt das Backend mittendrin eine Anmeldung (abgelaufen, neues Passwort), den Stand neu holen
  useEffect(() => onLoginRequired(() => void client.invalidateQueries({ queryKey: authKey })), [client]);
  return useQuery({ queryKey: authKey, queryFn: getAuthStatus, retry: false });
}

export function useLogin() {
  const client = useQueryClient();
  return useMutation({ mutationFn: login, onSuccess: (status) => switchTo(client, status) });
}

export function useLogout() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: logout,
    onSuccess: () => switchTo(client, { password_set: true, logged_in: false }),
  });
}
