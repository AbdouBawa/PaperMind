/** Aufrufe ans Backend. */

import { api, toQuery } from "@/lib/apiClient";
import type { DocumentPerson, Person, PersonChoice } from "./types";

const body = (value: object) => JSON.stringify(value);

export const getPersons = () => api<Person[]>("/persons");

export const createPerson = (name: string) => api<Person>("/persons", { method: "POST", body: body({ name }) });

export const renamePerson = (id: number, name: string) =>
  api<Person>(`/persons/${id}`, { method: "PATCH", body: body({ name }) });

export const mergePerson = (id: number, into: number) =>
  api<Person>(`/persons/${id}/merge`, { method: "POST", body: body({ into }) });

export const deletePerson = (id: number, options: { replacement_id?: number; without_person?: boolean }) =>
  api<void>(`/persons/${id}${toQuery(options)}`, { method: "DELETE" });

export const getDocumentPerson = (uploadId: number) => api<DocumentPerson>(`/uploads/${uploadId}/person`);

export const setDocumentPerson = (uploadId: number, choice: PersonChoice) =>
  api<DocumentPerson>(`/uploads/${uploadId}/person`, { method: "PUT", body: body(choice) });
