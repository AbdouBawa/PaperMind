import { useDocumentPerson } from "@/features/persons/queries";
import { PersonPicker } from "./PersonPicker";

/** Person auf der Detailseite eines Dokuments. */
export function DocumentPersonField({ uploadId }: { uploadId: number }) {
  const link = useDocumentPerson(uploadId);
  if (link.isPending) return <span className="text-faint">lädt …</span>;
  // Noch nicht ausgewertet: Es gibt noch keine Zuordnung
  if (link.isError) return <span className="text-faint">ohne Angabe</span>;
  return <PersonPicker link={link.data} />;
}
