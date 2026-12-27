/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createBox, deleteBox, getBoxes, getPlace, setBoxActive, setPlace } from "./api";
import type { PlaceInput } from "./types";

const queryKeys = {
  boxes: ["boxes"] as const,
  place: (uploadId: number) => ["boxes", "place", uploadId] as const,
};

/** Neue Uploads zählen im Hintergrund weiter, darum bei jedem Öffnen neu laden. */
export const useBoxes = () => useQuery({ queryKey: queryKeys.boxes, queryFn: getBoxes, refetchOnMount: "always" });

export const usePlace = (uploadId: number) =>
  useQuery({ queryKey: queryKeys.place(uploadId), queryFn: () => getPlace(uploadId) });

/** Der Ablageort steht auch an den Aufgaben. */
function useInvalidateBoxes() {
  const client = useQueryClient();
  return () => Promise.all([["boxes"], ["tasks"]].map((queryKey) => client.invalidateQueries({ queryKey })));
}

export function useCreateBox() {
  return useMutation({ mutationFn: createBox, onSuccess: useInvalidateBoxes() });
}

export function useSetBoxActive() {
  return useMutation({
    mutationFn: ({ number, active }: { number: number; active: boolean }) => setBoxActive(number, active),
    onSuccess: useInvalidateBoxes(),
  });
}

export function useDeleteBox() {
  const invalidate = useInvalidateBoxes();
  return useMutation({
    mutationFn: ({ number, withPlaces }: { number: number; withPlaces: boolean }) => deleteBox(number, withPlaces),
    // Auch nach einem Fehler: Dann liegt inzwischen etwas in der Kiste
    onSettled: invalidate,
  });
}

export function useSetPlace(uploadId: number) {
  return useMutation({
    mutationFn: (place: PlaceInput) => setPlace(uploadId, place),
    onSuccess: useInvalidateBoxes(),
  });
}
