/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { AuthStatus } from "./types";

export const getAuthStatus = () => api<AuthStatus>("/auth/status");

export const login = (password: string) =>
  api<AuthStatus>("/auth/login", { method: "POST", body: JSON.stringify({ password }) });

export const logout = () => api<void>("/auth/logout", { method: "POST" });
