/** Aufrufe ans Backend. */

import { ApiError, BACKEND_DOWN_MESSAGE, api, errorFromBody, toQuery } from "@/lib/apiClient";
import type { Upload, UploadConfig } from "./types";

export const getUploadConfig = () => api<UploadConfig>("/uploads/config");

export const getUploads = (limit = 20) => api<Upload[]>(`/uploads${toQuery({ limit })}`);

export const getUpload = (id: number) => api<Upload>(`/uploads/${id}`);

/** Wiederholt den Schritt, an dem ein Upload gescheitert ist (Übergabe, Lesen oder Auswerten). */
export const retryUpload = (id: number) => api<Upload>(`/uploads/${id}/retry`, { method: "POST" });

/**
 * Lädt eine Datei hoch und meldet den Fortschritt (0 bis 1).
 * XMLHttpRequest statt fetch, weil fetch keinen Upload-Fortschritt liefert.
 */
export function uploadFile(
  file: File,
  documentType: string | null,
  onProgress: (fraction: number) => void,
): Promise<Upload> {
  return new Promise((resolve, reject) => {
    const form = new FormData();
    form.append("file", file, file.name);
    if (documentType) form.append("document_type", documentType);

    const request = new XMLHttpRequest();
    request.open("POST", "/api/uploads");
    request.setRequestHeader("Accept", "application/json");
    request.upload.addEventListener("progress", (event) => {
      if (event.lengthComputable) onProgress(event.loaded / event.total);
    });
    request.addEventListener("error", () => reject(new ApiError(BACKEND_DOWN_MESSAGE, 0, "backend_unreachable")));
    request.addEventListener("load", () => {
      let body: unknown = null;
      try {
        body = JSON.parse(request.responseText);
      } catch {
        // keine JSON-Antwort, wird unten als Fehler behandelt
      }
      if (request.status >= 200 && request.status < 300 && body) {
        resolve(body as Upload);
      } else {
        reject(errorFromBody(body, request.status));
      }
    });
    request.send(form);
  });
}
