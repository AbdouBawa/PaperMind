/**
 * Chat und Suche über die eigenen Dokumente (Meilenstein 2).
 * „Fragen“: Das Backend sucht passende Abschnitte und ein lokales Sprachmodell antwortet daraus, mit Quellen.
 * „Suchen“: zeigt die gefundenen Abschnitte selbst. Durchsuchbar sind nur Dokumente, die nach dem Upload gelesen wurden.
 */

import { useMutation } from "@tanstack/react-query";
import { ChevronDown, Eject, FileText, Search, SendHorizontal } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Link } from "react-router-dom";
import { askDocuments, searchDocuments } from "../api/endpoints";
import type { ChatAnswer, SearchHit } from "../api/types";
import { EmptyState, ErrorState, LoadingState } from "../components/states";
import { Button, FIELD_CLASS, PageHeader, TextInput } from "../components/ui";
import { useEjectModels, useModels, useSetModel } from "../hooks/queries";
import { cn } from "../lib/cn";

type Mode = "fragen" | "suchen";

const EXAMPLE_QUESTIONS = [
  "Bis wann kann ich Widerspruch einlegen?",
  "Wie hoch ist der monatliche Beitrag?",
  "Welche Kündigungsfrist gilt?",
];

export function ChatPage() {
  const [mode, setMode] = useState<Mode>("fragen");
  return (
    <>
      <PageHeader
        title="Chat"
        description="Fragen an die eigenen Dokumente stellen oder darin suchen. Alles läuft auf diesem Rechner."
      />
      <div
        role="group"
        aria-label="Art der Anfrage"
        className="mb-6 inline-flex rounded-lg border border-line-strong p-1"
      >
        {(["fragen", "suchen"] as const).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={mode === value}
            onClick={() => setMode(value)}
            className={cn(
              "h-11 rounded-md px-4 text-[0.933rem] transition-colors duration-150 md:h-9",
              mode === value ? "bg-raised font-semibold text-ink" : "text-muted hover:text-ink",
            )}
          >
            {value === "fragen" ? "Fragen" : "Suchen"}
          </button>
        ))}
      </div>
      {mode === "fragen" ? (
        <>
          <ModelPicker />
          <AskPanel />
        </>
      ) : (
        <SearchPanel />
      )}
    </>
  );
}

// ------------------------------------------------------------------ Modell

/**
 * Wählt das Chat-Modell (gilt für Chat und Auswertung, bis das Backend neu startet) und wirft Modelle aus.
 * Ein noch nicht geladenes Modell lädt das Backend mit festem Kontext und wirft das bisherige aus. Das dauert.
 */
function ModelPicker() {
  const models = useModels();
  const change = useSetModel();
  const eject = useEjectModels();
  if (models.isPending) return null;
  if (models.isError) {
    return <p className="mb-4 text-[0.867rem] text-muted">Modellliste nicht abrufbar. Läuft LM Studio?</p>;
  }
  const { current, available } = models.data;
  // Das aktuelle Modell steht immer in der Liste, auch wenn LM Studio es nicht (mehr) führt
  const options = available.some((entry) => entry.name === current)
    ? available
    : [{ name: current, loaded: false }, ...available];
  const busy = change.isPending || eject.isPending;
  const currentLoaded = options.find((entry) => entry.name === current)?.loaded ?? false;
  const error = change.error ?? eject.error;
  return (
    <div className="mb-5 max-w-3xl">
      <label htmlFor="model-select" className="mb-1.5 block text-[0.933rem] text-muted">
        Modell für Chat und Auswertung
      </label>
      <div className="flex items-center gap-2">
        <div className="relative min-w-0 flex-1">
          <select
            id="model-select"
            className={cn(FIELD_CLASS, "appearance-none pr-10")}
            value={current}
            disabled={busy}
            onChange={(event) => {
              eject.reset();
              change.mutate(event.target.value);
            }}
          >
            {options.map((entry) => (
              <option key={entry.name} value={entry.name}>
                {entry.name}
                {entry.loaded ? "" : " (nicht geladen)"}
              </option>
            ))}
          </select>
          <ChevronDown
            className="pointer-events-none absolute right-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted"
            strokeWidth={2}
            aria-hidden="true"
          />
        </div>
        <Button
          type="button"
          variant="ghost"
          disabled={busy}
          title="Gibt den Arbeitsspeicher frei (Chat- und Lese-Modell)"
          onClick={() => {
            change.reset();
            eject.mutate();
          }}
        >
          <Eject className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">Modell auswerfen</span>
          <span className="sm:hidden">Auswerfen</span>
        </Button>
      </div>
      {change.isPending && (
        <p className="mt-1.5 text-[0.867rem] text-muted">Lädt das Modell, das kann eine Minute dauern …</p>
      )}
      {eject.isPending && <p className="mt-1.5 text-[0.867rem] text-muted">Wirft die Modelle aus …</p>}
      {error && (
        <p role="alert" className="mt-1.5 text-[0.867rem] text-danger">
          {error instanceof Error ? error.message : "Das hat nicht geklappt."}
        </p>
      )}
      {!busy && !currentLoaded && (
        <p className="mt-1.5 text-[0.867rem] text-muted">
          „{current}“ ist nicht geladen.{" "}
          <button
            type="button"
            className="text-accent underline underline-offset-4 hover:text-accent-strong"
            onClick={() => {
              eject.reset();
              change.mutate(current);
            }}
          >
            Jetzt laden
          </button>{" "}
          (mit dem richtigen Kontext). Sonst lädt LM Studio es womöglich selbst, mit seinem eigenen Kontext.
        </p>
      )}
      <p className="mt-1.5 text-[0.867rem] text-muted">
        Beim Beenden der App (npm stop) und nach längerem Leerlauf werden die Modelle automatisch ausgeworfen. Der Knopf
        macht es sofort. Die Wahl gilt bis zum Neustart des Backends.
      </p>
    </div>
  );
}

// ------------------------------------------------------------------ Fragen

function AskPanel() {
  const [question, setQuestion] = useState("");
  const [answers, setAnswers] = useState<ChatAnswer[]>([]);
  const ask = useMutation({
    mutationFn: askDocuments,
    onSuccess: (answer) => {
      setAnswers((previous) => [answer, ...previous]);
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
        <TextInput
          aria-label="Frage an die Dokumente"
          placeholder="Frage stellen, z. B. Bis wann muss ich zahlen?"
          value={question}
          maxLength={500}
          onChange={(event) => setQuestion(event.target.value)}
        />
        <Button type="submit" variant="primary" aria-label="Fragen" disabled={!question.trim() || ask.isPending}>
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
          onRetry={() => ask.mutate(ask.variables!)}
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
        {answers.map((answer, index) => (
          <li key={answers.length - index} className="fade-in border-t border-line pt-5">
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

// ------------------------------------------------------------------ Suchen

function SearchPanel() {
  const [query, setQuery] = useState("");
  const search = useMutation({ mutationFn: (q: string) => searchDocuments(q) });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (query.trim() && !search.isPending) search.mutate(query.trim());
  }

  return (
    <section className="max-w-3xl" aria-label="Suche in den Dokumenten">
      <form className="flex items-center gap-2" onSubmit={submit}>
        <TextInput
          type="search"
          aria-label="Suchbegriff"
          placeholder="Stichwort oder Frage, z. B. Kündigungsfrist"
          value={query}
          maxLength={500}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Button type="submit" variant="primary" aria-label="Suchen" disabled={!query.trim() || search.isPending}>
          <Search className="h-4 w-4" aria-hidden="true" />
          <span className="hidden sm:inline">Suchen</span>
        </Button>
      </form>

      {search.isPending && <LoadingState label="Sucht" />}
      {search.isError && (
        <ErrorState
          className="mt-6"
          error={search.error}
          title="Suche gescheitert"
          onRetry={() => search.mutate(search.variables!)}
        />
      )}
      {search.isSuccess && search.data.hits.length === 0 && (
        <EmptyState className="mt-6" title="Nichts gefunden">
          Durchsucht werden nur Dokumente, die nach dem Hochladen gelesen wurden. Anderes Stichwort versuchen.
        </EmptyState>
      )}
      {search.isSuccess && search.data.hits.length > 0 && (
        <>
          <p className="mt-6 mb-1 text-[0.867rem] text-muted">
            {search.data.hits.length} Stellen für „{search.data.query}“, die beste zuerst
          </p>
          <ul className="border-t border-line">
            {search.data.hits.map((hit) => (
              <HitItem key={hit.chunk_id} hit={hit} />
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

// ------------------------------------------------------------ gemeinsam

function HitItem({ hit, number }: { hit: SearchHit; number?: number }) {
  const pages = hit.pages.length > 0 ? `Seite ${hit.pages.join(", ")}` : null;
  const title = hit.filename ?? `Upload ${hit.upload_id}`;
  return (
    <li className="border-b border-line py-3">
      <p className="flex min-w-0 flex-wrap items-center gap-x-2 text-[0.867rem]">
        {number !== undefined && <span className="num font-semibold">[{number}]</span>}
        <FileText className="h-3.5 w-3.5 shrink-0 text-faint" aria-hidden="true" />
        {hit.paperless_doc_id ? (
          <Link
            to={`/dokumente/${hit.paperless_doc_id}`}
            className="min-w-0 truncate font-medium text-accent underline underline-offset-4 hover:text-accent-strong"
          >
            {title}
          </Link>
        ) : (
          <span className="min-w-0 truncate font-medium">{title}</span>
        )}
        {pages && <span className="num text-muted">· {pages}</span>}
      </p>
      {hit.headings.length > 0 && <p className="mt-1 text-[0.867rem] text-muted">{hit.headings.join(" › ")}</p>}
      <p className="mt-1 line-clamp-3 text-[0.933rem] whitespace-pre-line">{hit.text}</p>
    </li>
  );
}
