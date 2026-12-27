/** Aufrufe ans Backend. */

import { api, toQuery } from "@/lib/apiClient";
import type { ReviewItem } from "./types";

export const getReview = (limit = 100) => api<ReviewItem[]>(`/review${toQuery({ limit })}`);
