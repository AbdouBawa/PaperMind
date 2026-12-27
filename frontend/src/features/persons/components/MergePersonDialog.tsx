import { useState } from "react";
import { Dropdown } from "@/components/ui/Dropdown";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { useMergePerson } from "@/features/persons/queries";
import type { Person } from "@/features/persons/types";

/** Zwei Einträge sind dieselbe Person: Dokumente und Schreibweisen gehen auf die gewählte über. */
export function MergePersonDialog({
  person,
  others,
  onClose,
}: {
  person: Person;
  others: Person[];
  onClose: () => void;
}) {
  const merge = useMergePerson();
  const [target, setTarget] = useState("");
  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent
        title={`„${person.name}“ zusammenführen`}
        description="Alle Dokumente gehen an die gewählte Person. Diese Schreibweise wird künftig ihr zugeordnet."
      >
        <Label htmlFor="person-target">Ist dieselbe Person wie</Label>
        <Dropdown
          id="person-target"
          label="Ist dieselbe Person wie"
          className="mt-1.5"
          value={target}
          onChange={setTarget}
          options={[
            { value: "", label: "Bitte wählen" },
            ...others.map((other) => ({ value: String(other.id), label: other.name })),
          ]}
        />
        {merge.isError && <ErrorState className="mt-4" title="Nicht zusammengeführt" error={merge.error} />}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Abbrechen
          </Button>
          <Button
            disabled={target === "" || merge.isPending}
            onClick={() => merge.mutate({ id: person.id, into: Number(target) }, { onSuccess: onClose })}
          >
            Zusammenführen
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
