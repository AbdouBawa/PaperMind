/** Eine Zeile der Übersicht: Datei, Typ, Zeitpunkt und Stand, bei Fehlern mit „Erneut versuchen“. */

import { AlertTriangle, Check, Clock, LoaderCircle, RotateCw } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { staggerProps } from "@/components/ui/motion";
import { useRetryUpload } from "@/features/uploads/queries";
import type { Upload } from "@/features/uploads/types";
import { type UploadState, uploadState } from "@/features/uploads/uploadState";
import { errorMessage } from "@/lib/apiClient";
import { cn } from "@/lib/cn";
import { formatDateTime } from "@/lib/format";

const LOOKS: Record<UploadState["step"], { icon: typeof Check; color: string; spin?: boolean }> = {
  busy: { icon: LoaderCircle, color: "text-warn", spin: true },
  waiting: { icon: Clock, color: "text-warn" },
  done: { icon: Check, color: "text-ok" },
  failed: { icon: AlertTriangle, color: "text-danger" },
};

interface UploadLineProps {
  upload: Upload;
  intro?: boolean;
  index?: number;
}

export function UploadLine({ upload, intro = false, index = 0 }: UploadLineProps) {
  const retry = useRetryUpload();
  const state = uploadState(upload);
  const { icon: Icon, color, spin } = LOOKS[state.step];
  const name = <span className="block truncate font-medium">{upload.filename}</span>;
  return (
    <li {...staggerProps(intro, index)} className={cn("border-b border-line py-3", intro && "stagger-in")}>
      {upload.paperless_doc_id ? (
        <Link to={`/dokumente/${upload.paperless_doc_id}`} className="hover:text-accent">
          {name}
        </Link>
      ) : (
        name
      )}
      <p className="mt-0.5 flex flex-wrap items-center justify-between gap-x-3 text-[0.867rem] text-muted">
        <span>
          {upload.chosen_type ?? upload.ai_type ?? "Typ bestimmt die KI"} ·{" "}
          <span className="num">{formatDateTime(upload.created_at)}</span>
        </span>
        <span className={cn("inline-flex items-center gap-1.5 font-medium", color)}>
          <Icon className={cn("h-3.5 w-3.5", spin && "animate-spin")} aria-hidden="true" />
          {state.label}
        </span>
      </p>
      {state.reason && (
        <p className={cn("mt-1 text-[0.8rem]", state.step === "failed" ? "text-danger" : "text-muted")}>
          {state.reason}
        </p>
      )}
      {state.step === "failed" && (
        <Button
          variant="outline"
          size="sm"
          className="mt-2"
          disabled={retry.isPending}
          onClick={() => retry.mutate(upload.id)}
        >
          <RotateCw className="h-3.5 w-3.5" aria-hidden="true" />
          Erneut versuchen
        </Button>
      )}
      {retry.isError && (
        <p role="alert" className="mt-1 text-[0.8rem] text-danger">
          {errorMessage(retry.error)}
        </p>
      )}
    </li>
  );
}
