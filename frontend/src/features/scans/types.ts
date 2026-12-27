/** Datentypen der Backend-API für den Scan-Ordner (siehe docs/api.md). */

/** Datei aus dem Scan-Ordner, aus der kein neues Dokument wurde. */
export interface ScanNotice {
  id: number;
  filename: string;
  kind: "vorhanden" | "fehler";
  text: string;
  /** Bei „vorhanden“ das Dokument, das es schon gibt */
  paperless_doc_id: number | null;
  created_at: string;
}

export interface ScanOverview {
  enabled: boolean;
  /** Warum der Ordner gerade nicht überwacht wird */
  problem: string | null;
  /** Dateien, die noch kopiert oder geprüft werden */
  pending: number;
  notices: ScanNotice[];
}
