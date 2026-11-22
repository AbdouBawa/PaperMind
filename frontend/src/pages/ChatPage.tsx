/** Chat: Platzhalter. Zeigt nur, wie die Seite gedacht ist. */

import { SendHorizontal } from "lucide-react";
import { staggerProps, useIntroOnce } from "../components/motion";
import { cn } from "../lib/cn";
import { Button, PageHeader, PreviewNote, TextInput } from "../components/ui";

const EXAMPLE_QUESTIONS = [
  "Welche Rechnungen sind diesen Monat fällig?",
  "Bis wann kann ich gegen den Abfallgebührenbescheid Widerspruch einlegen?",
  "Wie hoch war meine Stromabrechnung im Oktober?",
  "Welche Verträge kann ich bis Jahresende kündigen?",
];

export function ChatPage() {
  const intro = useIntroOnce();
  return (
    <>
      <PageHeader title="Chat" description="Fragen an die eigenen Dokumente stellen." />
      <PreviewNote>
        Der Chat kommt in Meilenstein 2. Die Antworten entstehen dann im Backend, die Dokumente bleiben auf diesem Rechner.
      </PreviewNote>

      <section className="mt-8 max-w-3xl" aria-label="Beispielfragen">
        <p className="label mb-2">Solche Fragen werden möglich sein</p>
        <ul className="border-t border-line">
          {EXAMPLE_QUESTIONS.map((question, index) => (
            <li key={question} {...staggerProps(intro, index)} className={cn("border-b border-line py-3 text-muted", intro && "stagger-in")}>
              {question}
            </li>
          ))}
        </ul>

        <form className="mt-8 flex items-center gap-2" onSubmit={(event) => event.preventDefault()}>
          <TextInput disabled aria-label="Frage an die Dokumente" placeholder="Eingabe ist noch deaktiviert (kommt in Meilenstein 2)" />
          <Button type="submit" variant="primary" disabled>
            <SendHorizontal className="h-4 w-4" aria-hidden="true" />
            Senden
          </Button>
        </form>
      </section>
    </>
  );
}
