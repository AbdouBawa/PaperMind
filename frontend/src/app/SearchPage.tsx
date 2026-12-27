/** Eine Suche für alles: Dokumente nach Titel und Text, passende Stellen nach Bedeutung, und der Weg zum Chat. */

import { ArrowRight, MessageSquare } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { PageHeader, SectionTitle } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { SearchHits } from "@/features/chat/components/SearchHits";
import { DocumentTable } from "@/features/documents/components/DocumentTable";
import { toSections } from "@/features/documents/groups";
import { useDocuments } from "@/features/documents/queries";

const SHOWN = 5;

export function SearchPage() {
  const query = useSearchParams()[0].get("q")?.trim() ?? "";
  if (!query) {
    return (
      <>
        <PageHeader title="Suche" />
        <EmptyState title="Wonach suchst du?">Oben ein Stichwort oder eine Frage eingeben, z. B. Kaution.</EmptyState>
      </>
    );
  }
  return (
    <>
      <PageHeader
        title={`Suche: „${query}“`}
        actions={
          <Button asChild variant="outline" size="sm">
            <Link to={`/chat?${new URLSearchParams({ frage: query }).toString()}`}>
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
              Im Chat fragen
            </Link>
          </Button>
        }
      />
      <section aria-label="Dokumente">
        <SectionTitle>Dokumente</SectionTitle>
        <FoundDocuments query={query} />
      </section>
      <section aria-label="Passende Stellen" className="mt-12 max-w-3xl">
        <SectionTitle>Passende Stellen</SectionTitle>
        <SearchHits query={query} />
      </section>
    </>
  );
}

function FoundDocuments({ query }: { query: string }) {
  const documents = useDocuments({ q: query, sort: "-created", page: 1, page_size: SHOWN });
  if (documents.isPending || documents.isPlaceholderData) return <LoadingState label="Dokumente werden gesucht" />;
  if (documents.isError) {
    return (
      <ErrorState
        title="Die Dokumente konnten nicht durchsucht werden"
        error={documents.error}
        onRetry={() => void documents.refetch()}
      />
    );
  }
  const { count } = documents.data;
  if (count === 0) {
    return <EmptyState title="Kein Dokument">In keinem Titel oder Text steht dieser Begriff genau so.</EmptyState>;
  }
  const search = new URLSearchParams({ q: query }).toString();
  return (
    <>
      <DocumentTable sections={toSections(documents.data, "")} intro={false} address={`/suche?${search}`} />
      {count > SHOWN && (
        <Link
          to={`/dokumente?${search}`}
          className="mt-3 inline-flex min-h-11 items-center gap-1 text-accent underline-offset-4 hover:underline"
        >
          Alle {count} Dokumente ansehen
          <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Link>
      )}
    </>
  );
}
