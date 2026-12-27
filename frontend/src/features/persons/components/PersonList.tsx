import { Merge, Pencil, Plus, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { IconButton } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useCreatePerson, usePersons, useRenamePerson } from "@/features/persons/queries";
import type { Person } from "@/features/persons/types";
import { DeletePersonDialog } from "./DeletePersonDialog";
import { MergePersonDialog } from "./MergePersonDialog";
import { PersonNameDialog } from "./PersonNameDialog";

type Action = { kind: "new" } | { kind: "rename" | "merge" | "delete"; person: Person };

/** Personen im Haushalt unter „Einstellungen“. Neue entstehen meist von selbst aus dem Empfänger. */
export function PersonList() {
  const persons = usePersons();
  const [action, setAction] = useState<Action | null>(null);
  if (persons.isPending) return <LoadingState label="Personen werden geladen" />;
  if (persons.isError) {
    return (
      <ErrorState
        title="Die Personen konnten nicht geladen werden"
        error={persons.error}
        onRetry={() => void persons.refetch()}
      />
    );
  }
  return (
    <>
      <ul className="border-t border-line-strong">
        {persons.data.length === 0 && (
          <li className="border-b border-line py-3 text-muted">
            Noch keine. Eine Person entsteht von selbst, sobald ein Name als Empfänger gelesen wird.
          </li>
        )}
        {persons.data.map((person) => (
          <li key={person.id} className="flex items-center gap-2 border-b border-line py-1.5">
            <div className="min-w-0 flex-1">
              <Link to={`/dokumente?person=${person.id}`} className="group block" title="Dokumente ansehen">
                <span className="block truncate underline-offset-4 group-hover:underline">{person.name}</span>
                <span className="num block text-[0.867rem] text-accent">
                  {person.documents === 1 ? "1 Dokument" : `${person.documents} Dokumente`}
                </span>
              </Link>
            </div>
            <IconButton label={`${person.name} umbenennen`} onClick={() => setAction({ kind: "rename", person })}>
              <Pencil className="h-4 w-4" aria-hidden="true" />
            </IconButton>
            {persons.data.length > 1 && (
              <IconButton label={`${person.name} zusammenführen`} onClick={() => setAction({ kind: "merge", person })}>
                <Merge className="h-4 w-4" aria-hidden="true" />
              </IconButton>
            )}
            <IconButton label={`${person.name} löschen`} onClick={() => setAction({ kind: "delete", person })}>
              <Trash2 className="h-4 w-4" aria-hidden="true" />
            </IconButton>
          </li>
        ))}
      </ul>
      <Button variant="outline" size="sm" className="mt-4" onClick={() => setAction({ kind: "new" })}>
        <Plus className="h-4 w-4" aria-hidden="true" />
        Person hinzufügen
      </Button>
      {action && <PersonAction action={action} persons={persons.data} onClose={() => setAction(null)} />}
    </>
  );
}

function PersonAction({ action, persons, onClose }: { action: Action; persons: Person[]; onClose: () => void }) {
  const create = useCreatePerson();
  const rename = useRenamePerson();
  if (action.kind === "new") {
    return (
      <PersonNameDialog
        title="Person hinzufügen"
        initialName=""
        submitLabel="Hinzufügen"
        saving={create.isPending}
        error={create.error}
        onSubmit={(name) => create.mutate(name, { onSuccess: onClose })}
        onClose={onClose}
      />
    );
  }
  const { person } = action;
  const others = persons.filter((entry) => entry.id !== person.id);
  if (action.kind === "merge") return <MergePersonDialog person={person} others={others} onClose={onClose} />;
  if (action.kind === "delete") return <DeletePersonDialog person={person} others={others} onClose={onClose} />;
  return (
    <PersonNameDialog
      title="Person umbenennen"
      initialName={person.name}
      submitLabel="Speichern"
      saving={rename.isPending}
      error={rename.error}
      onSubmit={(name) => rename.mutate({ id: person.id, name }, { onSuccess: onClose })}
      onClose={onClose}
    />
  );
}
