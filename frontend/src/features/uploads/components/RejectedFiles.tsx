import { X } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { IconButton } from "@/components/ui/basics";
import type { RejectedFile } from "@/features/uploads/fileValidation";

/** Meldung über Dateien, die schon vor dem Hochladen aussortiert wurden. */
export function RejectedFiles({ files, onClose }: { files: (RejectedFile & { id: number })[]; onClose: () => void }) {
  return (
    <Alert className="mt-4">
      <div className="flex items-start justify-between gap-4">
        <AlertTitle>
          {files.length === 1 ? "Eine Datei wurde nicht angenommen" : `${files.length} Dateien wurden nicht angenommen`}
        </AlertTitle>
        <IconButton label="Hinweis schließen" className="-mr-2 -mt-1.5" onClick={onClose}>
          <X className="h-4 w-4" aria-hidden="true" />
        </IconButton>
      </div>
      <AlertDescription>
        <ul className="space-y-1">
          {files.map((entry) => (
            <li key={entry.id}>
              <span className="font-medium">{entry.name}</span>
              <span className="text-muted"> · {entry.reason}</span>
            </li>
          ))}
        </ul>
      </AlertDescription>
    </Alert>
  );
}
