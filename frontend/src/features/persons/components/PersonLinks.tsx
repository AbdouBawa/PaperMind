import { Link } from "react-router-dom";
import { SectionTitle } from "@/components/ui/basics";
import { ErrorState } from "@/components/ui/states";
import { usePersons } from "@/features/persons/queries";

/** Personen auf der Übersicht, jede führt zu ihren Dokumenten. Ohne Personen steht hier nichts. */
export function PersonLinks() {
  const persons = usePersons();
  if (persons.isPending || persons.data?.length === 0) return null;
  return (
    <section aria-label="Personen" className="mt-12">
      <SectionTitle
        aside={
          <Link
            to="/einstellungen"
            className="shrink-0 whitespace-nowrap text-[0.867rem] text-accent underline-offset-4 hover:underline"
          >
            Verwalten
          </Link>
        }
      >
        Dokumente nach Person
      </SectionTitle>
      {persons.isError ? (
        <ErrorState
          title="Die Personen konnten nicht geladen werden"
          error={persons.error}
          onRetry={() => void persons.refetch()}
        />
      ) : (
        <ul className="grid border-t border-line sm:grid-cols-2 sm:gap-x-10">
          {persons.data.map((person) => (
            <li key={person.id} className="border-b border-line">
              <Link
                to={`/dokumente?person=${person.id}`}
                className="flex min-h-11 items-center justify-between gap-3 py-2 underline-offset-4 hover:underline"
              >
                <span className="min-w-0 truncate font-medium">{person.name}</span>
                <span className="num shrink-0 text-[0.867rem] text-muted">
                  {person.documents === 1 ? "1 Dokument" : `${person.documents} Dokumente`}
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
