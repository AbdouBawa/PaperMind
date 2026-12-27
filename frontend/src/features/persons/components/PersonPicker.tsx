import { useState } from "react";
import { Dropdown } from "@/components/ui/Dropdown";
import { ErrorState } from "@/components/ui/states";
import { usePersons, useSetDocumentPerson } from "@/features/persons/queries";
import type { DocumentPerson } from "@/features/persons/types";
import { PersonNameDialog } from "./PersonNameDialog";

const NONE = "ohne";
const NEW = "neu";

/** Auswahl der Person zu einem Dokument, mit „ohne Person“ und „Neue Person“. Speichert sofort. */
export function PersonPicker({ link, id = "document-person" }: { link: DocumentPerson; id?: string }) {
  const persons = usePersons();
  const save = useSetDocumentPerson(link.upload_id);
  const [creating, setCreating] = useState(false);

  // Solange niemand entschieden hat, ist nichts gewählt, auch nicht „ohne Person“
  const open = link.needs_review
    ? [{ value: "", label: link.status === "unklar" ? "Bitte wählen" : "ohne Angabe" }]
    : [];
  const options = [
    ...open,
    ...(persons.data ?? []).map((person) => ({ value: String(person.id), label: person.name })),
    { value: NONE, label: "ohne Person" },
    { value: NEW, label: "Neue Person …" },
  ];
  const decided = link.person ? String(link.person.id) : NONE;

  function choose(value: string) {
    if (value === NEW) {
      save.reset();
      setCreating(true);
    } else if (value !== "") {
      save.mutate({ person_id: value === NONE ? null : Number(value) });
    }
  }

  return (
    <>
      <Dropdown
        id={id}
        label="Person"
        value={link.needs_review ? "" : decided}
        options={options}
        onChange={choose}
        disabled={persons.isPending || save.isPending}
      />
      {save.isError && !creating && (
        <ErrorState className="mt-2" title="Die Person wurde nicht gespeichert" error={save.error} />
      )}
      {creating && (
        <PersonNameDialog
          title="Neue Person"
          initialName={link.read_name ?? ""}
          submitLabel="Anlegen und zuordnen"
          saving={save.isPending}
          error={save.error}
          onSubmit={(name) => save.mutate({ new_name: name }, { onSuccess: () => setCreating(false) })}
          onClose={() => setCreating(false)}
        />
      )}
    </>
  );
}
