import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { useSearch } from "@/features/chat/queries";
import { HitItem } from "./HitItem";

/** Passende Stellen aus den gelesenen Dokumenten, auch wenn dort andere Wörter stehen als im Suchbegriff. */
export function SearchHits({ query }: { query: string }) {
  const search = useSearch(query);
  if (search.isPending) return <LoadingState label="Passende Stellen werden gesucht" />;
  if (search.isError) {
    return <ErrorState error={search.error} title="Suche gescheitert" onRetry={() => void search.refetch()} />;
  }
  if (search.data.hits.length === 0) {
    return (
      <EmptyState title="Keine passende Stelle">
        Durchsucht werden nur Dokumente, die PaperMind nach dem Hochladen gelesen hat.
      </EmptyState>
    );
  }
  return (
    <ul className="border-t border-line">
      {search.data.hits.map((hit) => (
        <HitItem key={hit.chunk_id} hit={hit} />
      ))}
    </ul>
  );
}
