import { useMutation } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { type FormEvent, useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { searchDocuments } from "@/features/chat/api";
import { HitItem } from "./HitItem";

export function SearchPanel() {
  const [query, setQuery] = useState("");
  const search = useMutation({ mutationFn: (q: string) => searchDocuments(q) });

  function submit(event: FormEvent) {
    event.preventDefault();
    if (query.trim() && !search.isPending) search.mutate(query.trim());
  }

  return (
    <section className="max-w-3xl" aria-label="Suche in den Dokumenten">
      <form className="flex items-center gap-2" onSubmit={submit}>
        <Input
          type="search"
          aria-label="Suchbegriff"
          placeholder="Stichwort oder Frage, z. B. Kündigungsfrist"
          value={query}
          maxLength={500}
          onChange={(event) => setQuery(event.target.value)}
        />
        <Button type="submit" aria-label="Suchen" disabled={!query.trim() || search.isPending}>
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
          onRetry={() => search.mutate(search.variables)}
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
