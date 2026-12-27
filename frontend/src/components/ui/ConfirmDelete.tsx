import { Trash2 } from "lucide-react";
import { useState } from "react";
import { Button } from "./button";

interface ConfirmDeleteProps {
  busy?: boolean;
  onDelete: () => void;
}

/** „Löschen“ mit Rückfrage an derselben Stelle, für Dialoge. */
export function ConfirmDelete({ busy, onDelete }: ConfirmDeleteProps) {
  const [asking, setAsking] = useState(false);
  if (!asking) {
    return (
      <Button variant="ghost" className="text-danger" disabled={busy} onClick={() => setAsking(true)}>
        <Trash2 className="h-4 w-4" aria-hidden="true" />
        Löschen
      </Button>
    );
  }
  return (
    <div role="alert" className="flex flex-wrap items-center gap-2">
      <span className="font-medium">Wirklich löschen?</span>
      <Button variant="outline" size="sm" className="text-danger" disabled={busy} onClick={onDelete}>
        Ja, löschen
      </Button>
      <Button variant="ghost" size="sm" onClick={() => setAsking(false)}>
        Nein
      </Button>
    </div>
  );
}
