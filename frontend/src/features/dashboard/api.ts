/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { Stats } from "./types";

export const getStats = () => api<Stats>("/stats");
