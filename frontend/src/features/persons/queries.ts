/** Serverdaten über TanStack Query: Schlüssel, Abrufe und Änderungen. */

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  createPerson,
  deletePerson,
  getDocumentPerson,
  getPersons,
  mergePerson,
  renamePerson,
  setDocumentPerson,
} from "./api";
import type { PersonChoice } from "./types";

const queryKeys = {
  persons: ["persons"] as const,
  documentPerson: (uploadId: number) => ["persons", "document", uploadId] as const,
};

export const usePersons = () => useQuery({ queryKey: queryKeys.persons, queryFn: getPersons });

export const useDocumentPerson = (uploadId: number) =>
  useQuery({
    queryKey: queryKeys.documentPerson(uploadId),
    queryFn: () => getDocumentPerson(uploadId),
    retry: false,
  });

/** Personen stehen auch an Dokumenten und in der Prüfliste. */
function useInvalidatePersons() {
  const client = useQueryClient();
  return () =>
    Promise.all(
      [["persons"], ["documents"], ["review"], ["records"]].map((queryKey) => client.invalidateQueries({ queryKey })),
    );
}

export function useCreatePerson() {
  return useMutation({ mutationFn: createPerson, onSuccess: useInvalidatePersons() });
}

export function useRenamePerson() {
  return useMutation({
    mutationFn: ({ id, name }: { id: number; name: string }) => renamePerson(id, name),
    onSuccess: useInvalidatePersons(),
  });
}

export function useMergePerson() {
  return useMutation({
    mutationFn: ({ id, into }: { id: number; into: number }) => mergePerson(id, into),
    onSuccess: useInvalidatePersons(),
  });
}

export function useDeletePerson() {
  return useMutation({
    mutationFn: ({ id, ...options }: { id: number; replacement_id?: number; without_person?: boolean }) =>
      deletePerson(id, options),
    onSuccess: useInvalidatePersons(),
  });
}

export function useSetDocumentPerson(uploadId: number) {
  return useMutation({
    mutationFn: (choice: PersonChoice) => setDocumentPerson(uploadId, choice),
    onSuccess: useInvalidatePersons(),
  });
}
