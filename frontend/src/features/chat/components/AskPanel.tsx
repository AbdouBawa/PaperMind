import { SendHorizontal } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { Conversation } from "@/features/chat/conversation";
import { AnswerItem } from "./AnswerItem";

const EXAMPLE_QUESTIONS = [
  "Was muss ich diese Woche erledigen?",
  "Bis wann kann ich Widerspruch einlegen?",
  "Welche Kündigungsfrist gilt?",
];

/** ``suggestion``: steht schon im Feld, z. B. aus der Suche. Abgeschickt wird sie erst vom Menschen. */
export function AskPanel({ answers, ask, decide, busy, suggestion }: Conversation & { suggestion: string }) {
  const [question, setQuestion] = useState(suggestion);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (!question.trim() || busy) return;
    void ask(question.trim());
    setQuestion("");
  }

  return (
    <section className="max-w-3xl" aria-label="Fragen an Dokumente und Aufgaben">
      <form className="flex items-center gap-2" onSubmit={submit}>
        <Input
          aria-label="Frage an Dokumente und Aufgaben"
          placeholder="Frage stellen, z. B. Bis wann muss ich zahlen?"
          value={question}
          maxLength={500}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Button type="submit" aria-label="Fragen" disabled={!question.trim() || busy}>
          <SendHorizontal className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">Fragen</span>
        </Button>
      </form>

      {answers.length === 0 && (
        <div className="mt-6">
          <p className="label mb-2">Zum Beispiel</p>
          <ul className="flex flex-wrap gap-2">
            {EXAMPLE_QUESTIONS.map((example) => (
              <li key={example}>
                <Button
                  size="sm"
                  variant="ghost"
                  className="h-auto min-h-11 whitespace-normal py-2 text-left md:min-h-9"
                  onClick={() => setQuestion(example)}
                >
                  {example}
                </Button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <ol className="mt-6 space-y-8">
        {answers.toReversed().map((answer) => (
          <AnswerItem
            key={answer.id}
            answer={answer}
            busy={busy}
            onRetry={() => void ask(answer.question, answer.uploadId)}
            onDecide={(taskId, decision) => decide(answer.id, taskId, decision)}
          />
        ))}
      </ol>
    </section>
  );
}
