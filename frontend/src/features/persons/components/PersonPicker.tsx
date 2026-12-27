import { X } from "lucide-react";
import { useState } from "react";
import { Dropdown } from "@/components/ui/Dropdown";
import { IconButton } from "@/components/ui/basics";
import { ErrorState } from "@/components/ui/states";
import { usePersons, useSetDocumentPerson } from "@/features/persons/queries";
import type { DocumentPerson, PersonChoice } from "@/features/persons/types";
import { PersonChecklist } from "./PersonChecklist";
import { PersonNameDialog } from "./PersonNameDialog";

const NONE = "ohne";
const NEW = "neu";

/** Personen eines Dokuments. Bei einem Brief an mehrere kommt zuerst die Rückfrage mit Mehrfachauswahl. */
export function PersonPicker({ link, id = "document-person" }: { link: DocumentPerson; id?: string }) {
  if (link.needs_review && link.several) return <PersonChecklist key={link.upload_id} link={link} />;
  return <PersonEditor link={link} id={id} />;
}

function hint({ needs_review: open, status, persons }: DocumentPerson): string {
  // Solange niemand entschieden hat, ist nichts gewählt, auch nicht „ohne Person“
  if (open) return status === "unklar" ? "Bitte wählen" : "ohne Angabe";
  return persons.length > 0 ? "Weitere Person hinzufügen" : "ohne Person";
}

/** Zeigt die Personen und lässt sie einzeln entfernen und ergänzen. Jede Änderung wird sofort gespeichert. */
function PersonEditor({ link, id }: { link: DocumentPerson; id: string }) {
  const persons = usePersons();
  const save = useSetDocumentPerson(link.upload_id);
  const [creating, setCreating] = useState(false);
  const current = link.persons.map((person) => person.id);
  const others = (persons.data ?? []).filter((person) => !current.includes(person.id));
  const options = [
    { value: "", label: hint(link) },
    ...others.map((person) => ({ value: String(person.id), label: person.name })),
    ...(link.needs_review ? [{ value: NONE, label: "ohne Person" }] : []),
    { value: NEW, label: "Neue Person …" },
  ];
  // Das Backend bekommt immer alle Personen des Dokuments
  const change = (choice: PersonChoice, onSuccess?: () => void) => save.mutate(choice, { onSuccess });

  function choose(value: string) {
    if (value === NEW) {
      save.reset();
      setCreating(true);
    } else if (value !== "") {
      change({ person_ids: value === NONE ? [] : [...current, Number(value)] });
    }
  }

  return (
    <>
      {link.persons.length > 0 && (
        <ul aria-label="Personen" className="mb-2">
          {link.persons.map((person) => (
            <li key={person.id} className="flex items-center justify-between gap-2">
              <span className="min-w-0 break-words font-medium">{person.name}</span>
              <IconButton
                label={`${person.name} entfernen`}
                disabled={save.isPending}
                onClick={() => change({ person_ids: current.filter((other) => other !== person.id) })}
              >
                <X className="h-4 w-4" aria-hidden="true" />
              </IconButton>
            </li>
          ))}
        </ul>
      )}
      <Dropdown
        id={id}
        label="Person"
        value=""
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
          initialName={current.length === 0 ? (link.read_name ?? "") : ""}
          submitLabel="Anlegen und zuordnen"
          saving={save.isPending}
          error={save.error}
          onSubmit={(name) => change({ person_ids: current, new_name: name }, () => setCreating(false))}
          onClose={() => setCreating(false)}
        />
      )}
    </>
  );
}
