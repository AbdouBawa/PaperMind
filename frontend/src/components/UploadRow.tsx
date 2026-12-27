/** Eine Zeile der Upload-Liste: Datei, Typ-Auswahl und der Stand des Vorgangs. */

import { AlertTriangle, Check, FileText, Image as ImageIcon, LoaderCircle, RotateCw, X } from "lucide-react";
import type { ExtractStatus, ReadStatus } from "../api/types";
import { Link } from "react-router-dom";
import { cn } from "../lib/cn";
import { fileExtension } from "../lib/fileValidation";
import { formatBytes } from "../lib/format";
import { StatusBadge } from "./StatusBadge";
import { TypeSelect } from "./TypeSelect";
import { Button, IconButton } from "./ui";

/**
 * Phasen einer Datei auf der Upload-Seite:
 * bereit → laedt → verarbeitung → fertig, oder an jeder Stelle → fehler.
 */
export type UploadPhase = "bereit" | "laedt" | "verarbeitung" | "fertig" | "fehler";

export interface UploadItem {
  key: string;
  file: File;
  /** Gewählter Dokumenttyp. Pflicht: Ohne Typ wird nicht hochgeladen. */
  documentType: string | null;
  phase: UploadPhase;
  /** Fortschritt der Übertragung, 0 bis 1 */
  progress: number;
  uploadId?: number;
  documentId?: number | null;
  error?: string;
  /** Lesen für Suche und Chat, läuft nach dem Upload im Backend */
  readStatus?: ReadStatus | null;
  readError?: string | null;
  readSeconds?: number | null;
  /** KI-Auswertung (Typ, Felder, Fristen), läuft nach dem Lesen */
  extractStatus?: ExtractStatus | null;
  extractError?: string | null;
  /** Die Seite hat aufgehört nachzufragen (Stand hängt oder Backend antwortet nicht) */
  pollStopped?: boolean;
}

interface UploadRowProps {
  item: UploadItem;
  typeOptions: string[];
  onTypeChange: (key: string, documentType: string) => void;
  onRemove: (key: string) => void;
  onRetry: (key: string) => void;
}

export function UploadRow({ item, typeOptions, onTypeChange, onRemove, onRetry }: UploadRowProps) {
  const { file, phase } = item;
  const isImage = fileExtension(file.name) !== ".pdf";
  const Icon = isImage ? ImageIcon : FileText;
  const editable = phase === "bereit" || phase === "fehler";
  const typeMissing = editable && !item.documentType;
  const percent = Math.round(item.progress * 100);

  return (
    <li className="pop-in grid grid-cols-[1fr_auto] items-center gap-x-4 gap-y-3 border-b border-line py-3.5 sm:grid-cols-[minmax(0,1fr)_14rem_auto]">
      <div className="flex min-w-0 items-center gap-3">
        <Icon className="h-4 w-4 shrink-0 text-faint" strokeWidth={1.75} aria-hidden="true" />
        <div className="min-w-0">
          <p className="truncate font-medium" title={file.name}>
            {file.name}
          </p>
          <p className="num text-[0.8rem] text-faint">{formatBytes(file.size)}</p>
        </div>
      </div>

      <div className="col-span-2 row-start-2 sm:col-span-1 sm:row-start-auto">
        <TypeSelect
          label={`Typ für ${file.name}`}
          value={item.documentType}
          options={typeOptions}
          disabled={!editable}
          invalid={typeMissing}
          onChange={(documentType) => onTypeChange(item.key, documentType)}
        />
        {typeMissing && <p className="mt-1 text-[0.8rem] text-danger">Bitte einen Typ wählen.</p>}
      </div>

      <div className="col-start-2 row-start-1 flex items-center justify-end sm:col-start-auto sm:row-start-auto">
        <IconButton label={`${file.name} entfernen`} disabled={phase === "laedt"} onClick={() => onRemove(item.key)}>
          <X className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </div>

      {phase !== "bereit" && (
        <div className="col-span-full" aria-live="polite">
          {phase === "laedt" && (
            <div className="flex items-center gap-3">
              <div
                role="progressbar"
                aria-label={`Übertragung von ${file.name}`}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-valuenow={percent}
                className="h-1 flex-1 overflow-hidden rounded-full bg-raised"
              >
                <div className="h-full bg-accent transition-[width] duration-200" style={{ width: `${percent}%` }} />
              </div>
              <span className="num w-10 text-right text-[0.8rem] text-muted">{percent} %</span>
            </div>
          )}

          {phase === "verarbeitung" && (
            <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.867rem] text-muted">
              <StatusBadge status="wird_verarbeitet" />
              Paperless liest die Datei ein. Das dauert meist einige Sekunden.
            </p>
          )}

          {phase === "fertig" && (
            <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[0.867rem]">
              <StatusBadge status="fertig" />
              {item.documentId ? (
                <Link
                  to={`/dokumente/${item.documentId}`}
                  className="text-accent underline underline-offset-4 hover:text-accent-strong"
                >
                  Dokument öffnen
                </Link>
              ) : (
                <span className="text-muted">Importiert. Das Dokument steht in der Dokumentenliste.</span>
              )}
            </p>
          )}

          {(phase === "verarbeitung" || phase === "fertig") && item.readStatus && (
            <ReadLine status={item.readStatus} error={item.readError} seconds={item.readSeconds} />
          )}
          {(phase === "verarbeitung" || phase === "fertig") && item.readStatus === "fertig" && item.extractStatus && (
            <ExtractLine status={item.extractStatus} error={item.extractError} />
          )}

          {item.pollStopped && (
            <p className="mt-1 text-[0.867rem] text-muted">
              Keine neue Rückmeldung, die Seite fragt nicht mehr nach. Was noch läuft, geht im Hintergrund weiter; den
              Stand zeigen Dokumentliste und Prüfen-Seite nach dem Neuladen.
            </p>
          )}

          {phase === "fehler" && (
            <div
              className={cn(
                "flex flex-wrap items-center justify-between gap-3 rounded-lg border-l-2 border-danger bg-danger-soft px-3 py-2",
              )}
            >
              <p className="min-w-0 text-[0.867rem]">
                <StatusBadge status="fehler" className="mr-2" />
                {item.error ?? "Unbekannter Fehler."}
              </p>
              <Button size="sm" onClick={() => onRetry(item.key)} disabled={!item.documentType}>
                <RotateCw className="h-3.5 w-3.5" aria-hidden="true" />
                Erneut versuchen
              </Button>
            </div>
          )}
        </div>
      )}
    </li>
  );
}

/** Stand der KI-Auswertung für die Prüfen-Seite. Ein Fehler hier ändert nichts an der Suche. */
function ExtractLine({ status, error }: { status: ExtractStatus; error?: string | null }) {
  if (status === "fehler") {
    return (
      <p className="mt-1 flex items-start gap-1.5 text-[0.867rem] text-warn">
        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Nicht ausgewertet. {error ?? "Die Auswertung ist gescheitert."} Suche und Chat gehen trotzdem.</span>
      </p>
    );
  }
  if (status === "fertig") {
    return (
      <p className="mt-1 flex items-center gap-1.5 text-[0.867rem] text-ok">
        <Check className="h-3.5 w-3.5" aria-hidden="true" />
        Ausgewertet ·{" "}
        <Link to="/pruefen" className="text-accent underline underline-offset-4 hover:text-accent-strong">
          auf der Prüfen-Seite ansehen
        </Link>
      </p>
    );
  }
  return (
    <p className="mt-1 flex items-center gap-1.5 text-[0.867rem] text-warn">
      <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
      Wird ausgewertet (Typ, Beträge, Fristen), kann 1 bis 2 Minuten dauern
    </p>
  );
}

/** Stand des Lesens für Suche und Chat. Immer mit Text und Symbol, nie nur als Farbe. */
function ReadLine({ status, error, seconds }: { status: ReadStatus; error?: string | null; seconds?: number | null }) {
  if (status === "fehler") {
    return (
      <p className="mt-2 flex items-start gap-1.5 text-[0.867rem] text-danger">
        <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>Nicht durchsuchbar. {error ?? "Das Lesen ist gescheitert."} Läuft LM Studio?</span>
      </p>
    );
  }
  if (status === "fertig") {
    return (
      <p className="mt-2 flex items-center gap-1.5 text-[0.867rem] text-ok">
        <Check className="h-3.5 w-3.5" aria-hidden="true" />
        Durchsuchbar{seconds != null && <span className="num text-muted"> · gelesen in {Math.round(seconds)} s</span>}
      </p>
    );
  }
  return (
    <p className="mt-2 flex items-center gap-1.5 text-[0.867rem] text-warn">
      <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
      {status === "wartet"
        ? "Wartet aufs Lesen für Suche und Chat"
        : "Wird gelesen für Suche und Chat (etwa 15 s je Seite)"}
    </p>
  );
}
