import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useBoxes, useSetPlace } from "@/features/boxes/queries";
import type { Box, Place, PlaceInput } from "@/features/boxes/types";

interface PlaceDialogProps {
  uploadId: number;
  place: Place;
  onClose: () => void;
}

/** Kiste und Blätter von Hand eintragen oder entfernen. */
export function PlaceDialog({ uploadId, place, onClose }: PlaceDialogProps) {
  const boxes = useBoxes();
  const save = useSetPlace(uploadId);
  const submit = (input: PlaceInput) => save.mutate(input, { onSuccess: onClose });
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent title="Ablageort">
        {save.isError && (
          <ErrorState className="mb-4" title="Der Ablageort wurde nicht gespeichert" error={save.error} />
        )}
        {boxes.isError ? (
          <ErrorState title="Die Kisten konnten nicht geladen werden" error={boxes.error} />
        ) : boxes.isPending ? (
          <LoadingState label="Kisten werden geladen" />
        ) : boxes.data.length === 0 ? (
          <p className="text-muted">Es gibt noch keine Kiste. Lege zuerst eine in den Einstellungen an.</p>
        ) : (
          <PlaceForm boxes={boxes.data} place={place} saving={save.isPending} onSubmit={submit} onClose={onClose} />
        )}
      </DialogContent>
    </Dialog>
  );
}

interface PlaceFormProps {
  boxes: Box[];
  place: Place;
  saving: boolean;
  onSubmit: (input: PlaceInput) => void;
  onClose: () => void;
}

function PlaceForm({ boxes, place, saving, onSubmit, onClose }: PlaceFormProps) {
  const [box, setBox] = useState(String(place.box ?? boxes.find((entry) => entry.active)?.number ?? boxes[0].number));
  const [first, setFirst] = useState(String(place.first_sheet ?? ""));
  const [last, setLast] = useState(String(place.last_sheet ?? ""));

  function submit(event: FormEvent) {
    event.preventDefault();
    if (box && first) onSubmit({ box: Number(box), first_sheet: Number(first), last_sheet: Number(last || first) });
  }

  return (
    <form onSubmit={submit}>
      <div className="grid grid-cols-3 gap-3">
        <NumberField id="place-box" label="Kiste" value={box} onChange={setBox} />
        <NumberField id="place-first" label="Von Blatt" value={first} onChange={setFirst} />
        <NumberField id="place-last" label="Bis Blatt" value={last} onChange={setLast} />
      </div>
      <DialogFooter>
        {place.text && (
          <Button variant="outline" disabled={saving} onClick={() => onSubmit({ box: null })}>
            Entfernen
          </Button>
        )}
        <Button variant="outline" onClick={onClose}>
          Abbrechen
        </Button>
        <Button type="submit" disabled={!box || !first || saving}>
          Speichern
        </Button>
      </DialogFooter>
    </form>
  );
}

interface NumberFieldProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
}

function NumberField({ id, label, value, onChange }: NumberFieldProps) {
  return (
    <div>
      <Label htmlFor={id}>{label}</Label>
      <Input
        id={id}
        className="num mt-1.5"
        type="number"
        inputMode="numeric"
        min={1}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
    </div>
  );
}
