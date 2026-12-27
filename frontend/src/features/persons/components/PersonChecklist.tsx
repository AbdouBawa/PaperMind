import { Plus } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { ErrorState } from "@/components/ui/states";
import { useCreatePerson, usePersons, useSetDocumentPerson } from "@/features/persons/queries";
import type { DocumentPerson, PersonRef } from "@/features/persons/types";
import { PersonNameDialog } from "./PersonNameDialog";

/** Wer gemeint sein könnte, steht oben. */
function likelyFirst(people: PersonRef[], candidates: PersonRef[]): PersonRef[] {
  const likely = new Set(candidates.map((person) => person.id));
  return [...people.filter((person) => likely.has(person.id)), ...people.filter((person) => !likely.has(person.id))];
}

/** Mehrfachauswahl für Briefe an mehrere („Familie Mustermann“). Gespeichert wird erst mit „Zuordnen“. */
export function PersonChecklist({ link }: { link: DocumentPerson }) {
  const persons = usePersons();
  const save = useSetDocumentPerson(link.upload_id);
  const create = useCreatePerson();
  const [checked, setChecked] = useState(link.preselected);
  const [naming, setNaming] = useState(false);

  // Inzwischen Gelöschte fallen weg, auch aus der Auswahl
  const people = likelyFirst(persons.data ?? link.candidates, link.candidates);
  const chosen = checked.filter((id) => people.some((person) => person.id === id));

  function add(name: string) {
    create.mutate(name, {
      onSuccess: (person) => {
        setChecked((current) => [...current, person.id]);
        setNaming(false);
      },
    });
  }

  return (
    <div>
      <ul aria-label="Personen" className="max-h-72 overflow-y-auto">
        {people.map((person) => (
          <PersonCheckbox
            key={person.id}
            id={`person-${link.upload_id}-${person.id}`}
            name={person.name}
            checked={checked.includes(person.id)}
            onChange={(on) =>
              setChecked((current) => (on ? [...current, person.id] : current.filter((id) => id !== person.id)))
            }
          />
        ))}
      </ul>
      <Button
        variant="ghost"
        size="sm"
        className="-ml-2"
        onClick={() => {
          create.reset();
          setNaming(true);
        }}
      >
        <Plus className="h-4 w-4" aria-hidden="true" />
        Neue Person …
      </Button>
      {link.remembered && (
        <p className="mt-1 text-[0.867rem] text-muted">
          PaperMind merkt sich die Antwort für spätere Briefe mit diesem Empfänger.
        </p>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        <Button
          size="sm"
          disabled={chosen.length === 0 || save.isPending}
          onClick={() => save.mutate({ person_ids: chosen })}
        >
          {chosen.length > 1 ? `${chosen.length} Personen zuordnen` : "Zuordnen"}
        </Button>
        <Button variant="outline" size="sm" disabled={save.isPending} onClick={() => save.mutate({ person_ids: [] })}>
          Ohne Person
        </Button>
      </div>
      {save.isError && <ErrorState className="mt-2" title="Die Auswahl wurde nicht gespeichert" error={save.error} />}
      {naming && (
        <PersonNameDialog
          title="Neue Person anlegen"
          description="Die Person wird sofort angelegt. Das Dokument gehört ihr erst nach „Zuordnen“."
          initialName=""
          submitLabel="Anlegen"
          saving={create.isPending}
          error={create.error}
          onSubmit={add}
          onClose={() => setNaming(false)}
        />
      )}
    </div>
  );
}

interface PersonCheckboxProps {
  id: string;
  name: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

function PersonCheckbox({ id, name, checked, onChange }: PersonCheckboxProps) {
  return (
    <li className="flex items-center gap-3 pl-1">
      <Checkbox id={id} checked={checked} onCheckedChange={(on) => onChange(on === true)} />
      <label htmlFor={id} className="flex min-h-11 min-w-0 flex-1 cursor-pointer items-center break-words md:min-h-9">
        {name}
      </label>
    </li>
  );
}
