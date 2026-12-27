import { Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Dropdown } from "@/components/ui/Dropdown";
import { IconButton } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useBoxes, useCreateBox, useSetBoxActive } from "@/features/boxes/queries";
import type { Box } from "@/features/boxes/types";
import { DeleteBoxDialog } from "./DeleteBoxDialog";

const NONE = "keine";

/** Kisten für das Papier unter „Einstellungen“: anlegen, löschen und wählen, welche gerade gefüllt wird. */
export function BoxList() {
  const boxes = useBoxes();
  const create = useCreateBox();
  const [deleting, setDeleting] = useState<number | null>(null);
  if (boxes.isPending) return <LoadingState label="Kisten werden geladen" />;
  if (boxes.isError) {
    return (
      <ErrorState
        title="Die Kisten konnten nicht geladen werden"
        error={boxes.error}
        onRetry={() => void boxes.refetch()}
      />
    );
  }
  // Aus der Liste, damit die Rückfrage den neuesten Stand zeigt
  const selected = boxes.data.find((box) => box.number === deleting);
  return (
    <>
      <p className="mb-4 max-w-2xl text-[0.933rem] text-muted">
        Damit du das Papier wiederfindest: Schreib die Nummer auf eine echte Kiste und leg jedes Blatt nach dem Scannen
        der Reihe nach hinein. PaperMind zählt mit, am Dokument steht dann zum Beispiel „Kiste 1, Blatt 12“. Ist die
        Kiste voll, leg hier die nächste an.
      </p>
      {boxes.data.length > 0 && <FillChoice boxes={boxes.data} />}
      <ul className="border-t border-line-strong">
        {boxes.data.length === 0 && (
          <li className="border-b border-line py-3 text-muted">
            Noch keine. Du brauchst sie nur, wenn du das Papier aufhebst.
          </li>
        )}
        {boxes.data.map((box) => (
          <BoxRow key={box.number} box={box} onDelete={() => setDeleting(box.number)} />
        ))}
      </ul>
      {create.isError && <ErrorState className="mt-4" title="Keine Kiste angelegt" error={create.error} />}
      <Button variant="outline" size="sm" className="mt-4" disabled={create.isPending} onClick={() => create.mutate()}>
        <Plus className="h-4 w-4" aria-hidden="true" />
        Neue Kiste
      </Button>
      {selected && <DeleteBoxDialog box={selected} onClose={() => setDeleting(null)} />}
    </>
  );
}

function FillChoice({ boxes }: { boxes: Box[] }) {
  const change = useSetBoxActive();
  const active = boxes.find((box) => box.active);
  function choose(value: string) {
    if (value !== NONE) change.mutate({ number: Number(value), active: true });
    else if (active) change.mutate({ number: active.number, active: false });
  }
  return (
    <div className="mb-5 max-w-sm">
      <Label htmlFor="box-active">Neues Papier kommt in</Label>
      <Dropdown
        id="box-active"
        label="Neues Papier kommt in"
        className="mt-1.5"
        value={active ? String(active.number) : NONE}
        disabled={change.isPending}
        onChange={choose}
        options={[
          ...boxes.map((box) => ({ value: String(box.number), label: `Kiste ${box.number}` })),
          { value: NONE, label: "keine Kiste" },
        ]}
      />
      {!active && <p className="mt-1.5 text-[0.867rem] text-muted">Neue Dokumente bekommen gerade keinen Ablageort.</p>}
      {change.isError && <ErrorState className="mt-4" title="Nicht gespeichert" error={change.error} />}
    </div>
  );
}

function BoxRow({ box, onDelete }: { box: Box; onDelete: () => void }) {
  const sheets = box.last_sheet === 1 ? "1 Blatt" : `${box.last_sheet} Blätter`;
  const documents = box.documents === 1 ? "1 Dokument" : `${box.documents} Dokumente`;
  return (
    <li className="flex items-center gap-3 border-b border-line py-1.5">
      <div className="min-w-0 flex-1">
        <p>Kiste {box.number}</p>
        <p className="num text-[0.867rem] text-muted">{box.last_sheet === 0 ? "leer" : `${sheets} · ${documents}`}</p>
      </div>
      <IconButton label={`Kiste ${box.number} löschen`} onClick={onDelete}>
        <Trash2 className="h-4 w-4" aria-hidden="true" />
      </IconButton>
    </li>
  );
}
