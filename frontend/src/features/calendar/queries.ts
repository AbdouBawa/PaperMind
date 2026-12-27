/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { createEvent, deleteEvent, getEvents, getFeed, renewFeed, updateEvent } from "./api";
import type { EventInput } from "./types";

const eventsKey = ["calendar-events"] as const;
const feedKey = ["calendar-feed"] as const;

/** Alle Termine auf einmal: Beim Blättern muss nichts nachgeladen werden, also verschwindet auch nichts. */
export const useEvents = () => useQuery({ queryKey: eventsKey, queryFn: getEvents });

function useInvalidateEvents() {
  const client = useQueryClient();
  return () => client.invalidateQueries({ queryKey: eventsKey });
}

/** Legt an (ohne `id`) oder ändert. */
export function useSaveEvent() {
  const onSuccess = useInvalidateEvents();
  return useMutation({
    mutationFn: ({ id, input }: { id?: number; input: EventInput }) =>
      id === undefined ? createEvent(input) : updateEvent(id, input),
    onSuccess,
  });
}

export function useConfirmEvent() {
  const onSuccess = useInvalidateEvents();
  return useMutation({ mutationFn: (id: number) => updateEvent(id, { confirmed: true }), onSuccess });
}

export function useDeleteEvent() {
  const onSuccess = useInvalidateEvents();
  return useMutation({ mutationFn: deleteEvent, onSuccess });
}

export const useFeed = (enabled: boolean) => useQuery({ queryKey: feedKey, queryFn: getFeed, enabled });

export function useRenewFeed() {
  const client = useQueryClient();
  return useMutation({ mutationFn: renewFeed, onSuccess: (feed) => client.setQueryData(feedKey, feed) });
}
