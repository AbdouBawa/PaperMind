import { useMutation } from "@tanstack/react-query";
import { SendHorizontal } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { askDocuments } from "@/features/chat/api";
import type { ChatAnswer } from "@/features/chat/types";
import { HitItem } from "./HitItem";

const EXAMPLE_QUESTIONS = [
  "Bis wann kann ich Widerspruch einlegen?",
  "Wie hoch ist der monatliche Beitrag?",
  "Welche Kündigungsfrist gilt?",
];

export function AskPanel() {
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<(ChatAnswer & { id: number })[]>([]);
  const ask = useMutation({
    mutationFn: askDocuments,
    onSuccess: (answer) => {
      setAnswers((previous) => [{ ...answer, id: previous.length }, ...previous]);
      setQuestion("");
    },
  });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (question.trim() && !ask.isPending) ask.mutate(question.trim());
  }

  return (
    <section className="max-w-3xl" aria-label="Fragen an die Dokumente">
      <form className="flex items-center gap-2" onSubmit={submit}>
        <Input
          aria-label="Frage an die Dokumente"
          placeholder="Frage stellen, z. B. Bis wann muss ich zahlen?"
          value={question}
          maxLength={500}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Button type="submit" aria-label="Fragen" disabled={!question.trim() || ask.isPending}>
          <SendHorizontal className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">Fragen</span>
        </Button>
      </form>

      {ask.isPending && <LoadingState label="Sucht passende Stellen und formuliert die Antwort" />}
      {ask.isError && (
        <ErrorState
          className="mt-6"
          error={ask.error}
          title="Keine Antwort"
          onRetry={() => ask.mutate(ask.variables)}
        />
      )}

      {answers.length === 0 && !ask.isPending && !ask.isError && (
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

      <ol className="mt-6 space-y-8" aria-live="polite">
        {answers.map((answer) => (
          <li key={answer.id} className="fade-in border-t border-line pt-5">
            <p className="text-[0.933rem] text-muted">{answer.question}</p>
            <p className="mt-2 text-[1.0625rem] leading-relaxed">{answer.answer}</p>
            <Sources answer={answer} />
          </li>
        ))}
      </ol>
    </section>
  );
}

function Sources({ answer }: { answer: ChatAnswer }) {
  const cited = answer.sources.filter((source) => source.cited);
  const others = answer.sources.filter((source) => !source.cited);
  if (answer.sources.length === 0) return null;
  return (
    <div className="mt-4">
      {cited.length > 0 && (
        <>
          <p className="label mb-1">Quellen</p>
          <ul className="border-t border-line">
            {cited.map((source) => (
              <HitItem key={source.chunk_id} hit={source} number={source.n} />
            ))}
          </ul>
        </>
      )}
      {others.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer py-2 text-[0.867rem] text-muted hover:text-ink">
            {cited.length > 0 ? `Weitere gefundene Stellen (${others.length})` : `Gefundene Stellen (${others.length})`}
          </summary>
          <ul className="border-t border-line">
            {others.map((source) => (
              <HitItem key={source.chunk_id} hit={source} number={source.n} />
            ))}
          </ul>
        </details>
      )}
    </div>
  );
}
