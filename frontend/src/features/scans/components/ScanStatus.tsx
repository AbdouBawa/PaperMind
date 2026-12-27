/** Stand des Scan-Ordners für die Übersicht. Zeigt nur etwas, wenn es etwas zu sagen gibt. */

import { AlertTriangle, Check, LoaderCircle, RotateCw } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { useRetryScan } from "@/features/scans/queries";
import type { ScanNotice, ScanOverview } from "@/features/scans/types";
import { errorMessage } from "@/lib/apiClient";

const SHOWN = 5;

export function ScanStatus({ scans }: { scans: ScanOverview }) {
  const retry = useRetryScan();
  const { problem, pending, notices } = scans;
  if (!problem && pending === 0 && notices.length === 0) return null;

  return (
    <section aria-label="Scan-Ordner" className="mb-8 text-[0.867rem]">
      {problem && <Problem text={problem} />}
      {pending > 0 && (
        <p className="flex items-center gap-1.5 py-2 text-warn">
          <LoaderCircle className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
          {pending === 1 ? "1 Datei im Scan-Ordner wird geprüft" : `${pending} Dateien im Scan-Ordner werden geprüft`}
        </p>
      )}
      <ul>
        {notices.slice(0, SHOWN).map((notice) => (
          <NoticeLine key={notice.id} notice={notice} busy={retry.isPending} onRetry={() => retry.mutate(notice.id)} />
        ))}
      </ul>
      {notices.length > SHOWN && <p className="py-2 text-muted">und {notices.length - SHOWN} weitere</p>}
      {retry.isError && <Problem text={errorMessage(retry.error)} />}
    </section>
  );
}

function Problem({ text }: { text: string }) {
  return (
    <p role="alert" className="flex items-start gap-1.5 py-2 text-danger">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      {text}
    </p>
  );
}

function NoticeLine({ notice, busy, onRetry }: { notice: ScanNotice; busy: boolean; onRetry: () => void }) {
  const failed = notice.kind === "fehler";
  const Icon = failed ? AlertTriangle : Check;
  return (
    <li className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1 border-b border-line py-2">
      <p className="flex min-w-0 items-start gap-1.5">
        <Icon
          className={failed ? "mt-0.5 h-3.5 w-3.5 shrink-0 text-danger" : "mt-0.5 h-3.5 w-3.5 shrink-0 text-muted"}
          aria-hidden="true"
        />
        <span className="min-w-0 break-words">
          <span className="font-medium">{notice.filename}</span>{" "}
          <span className={failed ? "text-danger" : "text-muted"}>{notice.text}</span>
        </span>
      </p>
      {failed && (
        <Button variant="outline" size="sm" disabled={busy} onClick={onRetry}>
          <RotateCw className="h-3.5 w-3.5" aria-hidden="true" />
          Erneut versuchen
        </Button>
      )}
      {!failed && notice.paperless_doc_id && (
        <Link to={`/dokumente/${notice.paperless_doc_id}`} className="text-accent underline underline-offset-4">
          Dokument öffnen
        </Link>
      )}
    </li>
  );
}
