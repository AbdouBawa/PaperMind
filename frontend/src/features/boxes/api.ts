/** Aufrufe ans Backend. */

import { api } from "@/lib/apiClient";
import type { Box, Place, PlaceInput } from "./types";

export const getBoxes = () => api<Box[]>("/boxes");

export const createBox = () => api<Box>("/boxes", { method: "POST" });

export const setBoxActive = (number: number, active: boolean) =>
  api<Box>(`/boxes/${number}`, { method: "PATCH", body: JSON.stringify({ active }) });

export const getPlace = (uploadId: number) => api<Place>(`/uploads/${uploadId}/place`);

export const setPlace = (uploadId: number, place: PlaceInput) =>
  api<Place>(`/uploads/${uploadId}/place`, { method: "PUT", body: JSON.stringify(place) });
