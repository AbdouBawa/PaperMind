import { ErrorState, LoadingState } from "@/components/ui/states";
import type { Answer } from "@/features/chat/conversation";
import type { ChatSource } from "@/features/chat/types";
import { AnswerTasks } from "./AnswerTasks";
import { HitItem } from "./HitItem";
import { Proposal } from "./Proposal";

interface AnswerItemProps {
  answer: Answer;
  busy: boolean;
  onRetry: () => void;
  onDecide: (taskId: number, decision: "confirmed" | "rejected") => void;
}

/** Eine Frage mit Antwort. Aufgaben und Quellen kommen aus den Werkzeugen, nicht aus dem Text des Modells. */
export function AnswerItem({ answer, busy, onRetry, onDecide }: AnswerItemProps) {
  const running = answer.state === "running";
  // Das Modell setzt manchmal trotz Anweisung Fettschrift
  const text = answer.text.replaceAll("**", "");
  return (
    <li className="fade-in border-t border-line pt-5">
      <p className="text-[0.933rem] text-muted">{answer.question}</p>
      {/* Vorgelesen wird erst die fertige Antwort, nicht jedes Wort */}
      <div aria-live="polite" aria-busy={running}>
        {text && <p className="mt-2 text-[1.0625rem] leading-relaxed whitespace-pre-line">{text}</p>}
      </div>
      {running && !text && <LoadingState label={answer.step ?? "Überlegt"} className="py-4" />}
      {answer.state === "failed" && (
        <ErrorState
          className="mt-4"
          title={text ? "Die Antwort ist unvollständig" : "Keine Antwort"}
          error={new Error(answer.error ?? "")}
          onRetry={busy ? undefined : onRetry}
        />
      )}
      {answer.proposals.map((task) => (
        <Proposal
          key={task.id}
          task={task}
          decision={answer.decided[task.id]}
          onDecide={(decision) => onDecide(task.id, decision)}
        />
      ))}
      {answer.taskLists.map((list) => (
        <AnswerTasks key={list.title} list={list} />
      ))}
      {!running && <Sources answer={answer} />}
    </li>
  );
}

function Sources({ answer }: { answer: Answer }) {
  const cited = answer.sources.filter((source) => answer.cited.includes(source.n));
  const others = answer.sources.filter((source) => !answer.cited.includes(source.n));
  return (
    <>
      {cited.length > 0 && (
        <div className="mt-4">
          <p className="label mb-1">Quellen</p>
          <SourceList sources={cited} />
        </div>
      )}
      {others.length > 0 && (
        <details className="mt-2">
          <summary className="cursor-pointer py-2 text-[0.867rem] text-muted hover:text-ink">
            {cited.length > 0 ? "Weitere gefundene Stellen" : "Gefundene Stellen"} ({others.length})
          </summary>
          <SourceList sources={others} />
        </details>
      )}
    </>
  );
}

function SourceList({ sources }: { sources: ChatSource[] }) {
  return (
    <ul className="border-t border-line">
      {sources.map(({ n, document, text, headings, pages }) => (
        <HitItem
          key={n}
          number={n}
          place={document.place}
          hit={{ ...document, filename: document.title, text, headings, pages }}
        />
      ))}
    </ul>
  );
}
