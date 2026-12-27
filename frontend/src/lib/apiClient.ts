/**
 * Dünne Hülle um fetch für die eigene Backend-API.
 * Die Oberfläche spricht ausschließlich mit /api des PaperMind-Backends,
 * nie direkt mit Paperless. Der Paperless-Token ist hier unbekannt.
 */

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(message: string, status: number, code: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

export const BACKEND_DOWN_MESSAGE = "Der PaperMind-Server antwortet nicht. Läuft das Backend?";

const loginListeners = new Set<() => void>();

/** Meldet sich, sobald das Backend eine Anmeldung verlangt (N04). Gibt das Abbestellen zurück. */
export function onLoginRequired(listener: () => void): () => void {
  loginListeners.add(listener);
  return () => {
    loginListeners.delete(listener);
  };
}

/** Liest die Fehlermeldung aus einer Antwort des Backends. Jede gescheiterte Anfrage kommt hier vorbei. */
export function errorFromBody(body: unknown, status: number): ApiError {
  if (body && typeof body === "object") {
    const { detail, code } = body as { detail?: unknown; code?: unknown };
    if (code === "login_required") loginListeners.forEach((listener) => listener());
    if (typeof detail === "string") {
      return new ApiError(detail, status, typeof code === "string" ? code : "unknown");
    }
  }
  // Ohne lesbare Antwort bei 5xx ist meist das Backend selbst nicht erreichbar (Proxy-Fehler)
  if (status >= 500) return new ApiError(BACKEND_DOWN_MESSAGE, status, "backend_unreachable");
  return new ApiError(`Unerwarteter Fehler (HTTP ${status}).`, status, "unknown");
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Accept", "application/json");
  if (typeof init.body === "string") headers.set("Content-Type", "application/json");

  let response: Response;
  try {
    response = await fetch(`/api${path}`, { ...init, headers });
  } catch {
    throw new ApiError(BACKEND_DOWN_MESSAGE, 0, "backend_unreachable");
  }

  if (response.status === 204) return undefined as T;
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) throw errorFromBody(body, response.status);
  return body as T;
}

/** Baut einen Query-String und lässt leere Werte weg. */
export function toQuery(params: object): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

/** Meldung für die Anzeige, egal welche Art von Fehler vorliegt. */
export function errorMessage(error: unknown): string {
  if (error instanceof Error && error.message) return error.message;
  return "Unbekannter Fehler.";
}
