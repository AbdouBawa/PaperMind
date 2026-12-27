import { AlertTriangle, Check, LoaderCircle } from "lucide-react";
import type { UploadStatus } from "@/features/uploads/types";
import { cn } from "@/lib/cn";

const LABELS: Record<UploadStatus, string> = {
  hochgeladen: "hochgeladen",
  wird_verarbeitet: "wird verarbeitet",
  fertig: "fertig",
  fehler: "Fehler",
  wird_getrennt: "wird getrennt",
  trennung_offen: "Trennung prüfen",
  getrennt: "in Dokumente getrennt",
  ersetzt: "ersetzt",
};

const COLORS: Record<UploadStatus, string> = {
  hochgeladen: "text-muted",
  wird_verarbeitet: "text-warn",
  fertig: "text-ok",
  fehler: "text-danger",
  wird_getrennt: "text-warn",
  trennung_offen: "text-warn",
  getrennt: "text-ok",
  ersetzt: "text-muted",
};

/** Importstatus eines Uploads als Text mit Symbol (nie nur als Farbe). */
export function StatusBadge({ status, className }: { status: UploadStatus; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 text-[0.867rem] font-medium transition-colors duration-150",
        COLORS[status],
        className,
      )}
    >
      {status === "wird_verarbeitet" && (
        <LoaderCircle className="fade-in h-3.5 w-3.5 animate-spin" aria-hidden="true" />
      )}
      {status === "fertig" && <Check className="pop-in h-3.5 w-3.5" aria-hidden="true" />}
      {status === "fehler" && <AlertTriangle className="fade-in h-3.5 w-3.5" aria-hidden="true" />}
      {LABELS[status]}
    </span>
  );
}
