/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { getStack, getStacks, mergeDocuments, splitStack } from "./api";

const queryKeys = {
  stacks: ["stacks"] as const,
  stack: (uploadId: number) => ["stacks", uploadId] as const,
};

/** Stapel, bei denen der Mensch die Trennung entscheidet. */
export const useStacks = () => useQuery({ queryKey: queryKeys.stacks, queryFn: getStacks });

export const useStack = (uploadId: number) =>
  useQuery({ queryKey: queryKeys.stack(uploadId), queryFn: () => getStack(uploadId) });

/** Aus einer Datei werden andere Dokumente: Fast jede Liste ist danach veraltet. */
function useInvalidateAll() {
  const client = useQueryClient();
  return () => client.invalidateQueries();
}

export function useSplitStack() {
  return useMutation({
    mutationFn: ({ uploadId, starts }: { uploadId: number; starts: number[] }) => splitStack(uploadId, starts),
    onSuccess: useInvalidateAll(),
  });
}

export function useMergeDocuments() {
  return useMutation({
    mutationFn: ({ uploadId, withUploadId }: { uploadId: number; withUploadId: number }) =>
      mergeDocuments(uploadId, withUploadId),
    onSuccess: useInvalidateAll(),
  });
}
