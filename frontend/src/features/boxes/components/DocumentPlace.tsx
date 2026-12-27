import { Pencil } from "lucide-react";
import { useState } from "react";
import { IconButton } from "@/components/ui/basics";
import { usePlace } from "@/features/boxes/queries";
import { PlaceDialog } from "./PlaceDialog";

/** Wo das Papier liegt, mit Stift zum Ändern oder Entfernen. */
export function DocumentPlace({ uploadId }: { uploadId: number }) {
  const place = usePlace(uploadId);
  const [editing, setEditing] = useState(false);
  if (place.isPending) return <span className="text-faint">…</span>;
  if (place.isError) return <span className="text-danger">nicht geladen</span>;
  return (
    <div className="flex items-center justify-between gap-2">
      <span className={place.data.text ? "num" : "text-faint"}>{place.data.text ?? "kein Ablageort"}</span>
      <IconButton label="Ablageort ändern" onClick={() => setEditing(true)}>
        <Pencil className="h-4 w-4" aria-hidden="true" />
      </IconButton>
      {editing && <PlaceDialog uploadId={uploadId} place={place.data} onClose={() => setEditing(false)} />}
    </div>
  );
}
