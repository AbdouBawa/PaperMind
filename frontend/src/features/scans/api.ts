/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { ScanOverview } from "./types";

export const getScans = () => api<ScanOverview>("/scans");

/** Legt eine Datei aus dem Unterordner „fehler“ zurück in den Scan-Ordner. */
export const retryScan = (id: number) => api<ScanOverview>(`/scans/${id}/retry`, { method: "POST" });
