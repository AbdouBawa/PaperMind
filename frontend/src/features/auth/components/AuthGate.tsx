import type { ReactNode } from "react";
import { useAuthStatus } from "@/features/auth/queries";
import { LoginPage } from "./LoginPage";

/**
 * Zeigt die App erst nach der Anmeldung, falls ein Passwort gesetzt ist.
 * Die Adresse bleibt dabei stehen, nach dem Anmelden steht man auf der gewünschten Seite.
 */
export function AuthGate({ children }: { children: ReactNode }) {
  const { data, isPending } = useAuthStatus();
  if (isPending) return null;
  if (data?.password_set && !data.logged_in) return <LoginPage />;
  // Antwortet das Backend nicht, melden das die Seiten selbst
  return children;
}
