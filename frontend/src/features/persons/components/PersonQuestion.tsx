import { Button } from "@/components/ui/button";
import { useSetDocumentPerson } from "@/features/persons/queries";
import type { DocumentPerson } from "@/features/persons/types";
import { PersonPicker } from "./PersonPicker";

/** Rückfrage unter „Prüfen“: Wem gehört das Dokument? Geht der Brief an mehrere, mit Mehrfachauswahl. */
export function PersonQuestion({ link }: { link: DocumentPerson }) {
  const save = useSetDocumentPerson(link.upload_id);
  return (
    <section aria-label="Person" className="mb-6 border-t border-line-strong py-4">
      <h3 className="font-medium">{link.needs_review ? "Wem gehört das Dokument?" : "Person"}</h3>
      <p className="mt-0.5 text-[0.9rem] text-muted">
        {link.read_name ? `Als Empfänger gelesen: „${link.read_name}“` : "Im Dokument steht kein lesbarer Empfänger."}
      </p>
      {!link.several && link.candidates.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-2">
          {link.candidates.map((candidate) => (
            <Button
              key={candidate.id}
              variant="outline"
              size="sm"
              disabled={save.isPending}
              onClick={() => save.mutate({ person_ids: [candidate.id] })}
            >
              Ist {candidate.name}
            </Button>
          ))}
        </div>
      )}
      <div className="mt-3 max-w-sm">
        <PersonPicker link={link} id="review-person" />
      </div>
    </section>
  );
}
