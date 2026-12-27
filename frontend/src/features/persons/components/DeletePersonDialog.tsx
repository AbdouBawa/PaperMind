import { useState } from "react";
import { Dropdown } from "@/components/ui/Dropdown";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { ErrorState } from "@/components/ui/states";
import { useDeletePerson } from "@/features/persons/queries";
import type { Person } from "@/features/persons/types";

const NONE = "ohne";

/** Löschen. Hat die Person Dokumente, muss man wählen, wem sie danach gehören. */
export function DeletePersonDialog({
  person,
  others,
  onClose,
}: {
  person: Person;
  others: Person[];
  onClose: () => void;
}) {
  const remove = useDeletePerson();
  const [target, setTarget] = useState("");
  const hasDocuments = person.documents > 0;

  function confirm() {
    const options = target === NONE ? { without_person: true } : target ? { replacement_id: Number(target) } : {};
    remove.mutate({ id: person.id, ...options }, { onSuccess: onClose });
  }

  return (
    <Dialog open onOpenChange={(open) => !open && onClose()}>
      <DialogContent
        title={`„${person.name}“ löschen?`}
        description={
          hasDocuments
            ? `${person.documents === 1 ? "1 Dokument gehört" : `${person.documents} Dokumente gehören`} dieser Person. Wem sollen sie danach gehören? Andere Personen am selben Dokument bleiben.`
            : "Zu dieser Person gibt es keine Dokumente."
        }
      >
        {hasDocuments && (
          <>
            <Label htmlFor="person-replacement">Dokumente gehen an</Label>
            <Dropdown
              id="person-replacement"
              label="Dokumente gehen an"
              className="mt-1.5"
              value={target}
              onChange={setTarget}
              options={[
                { value: "", label: "Bitte wählen" },
                ...others.map((other) => ({ value: String(other.id), label: other.name })),
                { value: NONE, label: "ohne Person" },
              ]}
            />
          </>
        )}
        {remove.isError && <ErrorState className="mt-4" title="Nicht gelöscht" error={remove.error} />}
        <DialogFooter>
          <Button variant="outline" onClick={onClose}>
            Abbrechen
          </Button>
          <Button disabled={(hasDocuments && target === "") || remove.isPending} onClick={confirm}>
            Löschen
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
