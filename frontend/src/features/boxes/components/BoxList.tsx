import { Plus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useBoxes, useCreateBox, useSetBoxActive } from "@/features/boxes/queries";
import type { Box } from "@/features/boxes/types";

/** Kisten für das Papier unter „Einstellungen“. Neue Dokumente zählen in die aktive. */
export function BoxList() {
  const boxes = useBoxes();
  const create = useCreateBox();
  const change = useSetBoxActive();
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
  const error = create.error ?? change.error;
  return (
    <>
      <p className="mb-3 text-[0.867rem] text-muted">
        Lege das Papier in der Reihenfolge in die aktive Kiste, in der du es scannst. PaperMind merkt sich zu jedem
        Dokument Kiste und Blatt.
      </p>
      <ul className="border-t border-line-strong">
        {boxes.data.length === 0 && (
          <li className="border-b border-line py-3 text-muted">
            Noch keine. Ohne Kiste bekommen Dokumente keinen Ablageort.
          </li>
        )}
        {boxes.data.map((box) => (
          <BoxRow
            key={box.number}
            box={box}
            busy={change.isPending}
            onChange={(active) => change.mutate({ number: box.number, active })}
          />
        ))}
      </ul>
      {error && <ErrorState className="mt-4" title="Die Änderung wurde nicht gespeichert" error={error} />}
      <Button variant="outline" size="sm" className="mt-4" disabled={create.isPending} onClick={() => create.mutate()}>
        <Plus className="h-4 w-4" aria-hidden="true" />
        Neue Kiste
      </Button>
    </>
  );
}

function BoxRow({ box, busy, onChange }: { box: Box; busy: boolean; onChange: (active: boolean) => void }) {
  const sheets = box.last_sheet === 1 ? "1 Blatt" : `${box.last_sheet} Blätter`;
  return (
    <li className="flex items-center gap-3 border-b border-line py-2">
      <div className="min-w-0 flex-1">
        <p>Kiste {box.number}</p>
        <p className="num text-[0.867rem] text-muted">
          {box.last_sheet === 0 ? "leer" : sheets}
          {box.active && <span className="text-accent"> · aktiv</span>}
        </p>
      </div>
      <Button
        variant="outline"
        size="sm"
        disabled={busy}
        aria-label={box.active ? `Kiste ${box.number} anhalten` : `Kiste ${box.number} weiterführen`}
        onClick={() => onChange(!box.active)}
      >
        {box.active ? "Anhalten" : "Weiterführen"}
      </Button>
    </li>
  );
}
