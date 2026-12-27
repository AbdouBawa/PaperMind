/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useQuery } from "@tanstack/react-query";
import { getReview } from "./api";

const queryKeys = {
  review: ["review"] as const,
};

/** Von der KI ausgewertete Uploads für die Prüfansicht. */
export const useReview = () => useQuery({ queryKey: queryKeys.review, queryFn: () => getReview() });
