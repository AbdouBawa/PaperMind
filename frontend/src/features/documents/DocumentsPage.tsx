/** Dokumente: Liste mit Suche, Filtern, Sortierung, Gruppen und Blättern (F12). Zustand siehe `listState.ts`. */

import { X } from "lucide-react";
import { Link } from "react-router-dom";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { cn } from "@/lib/cn";
import { DocumentFilters } from "./components/DocumentFilters";
import { DocumentTable } from "./components/DocumentTable";
import { Pager } from "./components/Pager";
import { toSections } from "./groups";
import { type ListState, useListState } from "./listState";
import { useDocuments } from "./queries";

export function DocumentsPage() {
  const list = useListState();
  const { von, bis } = list.filters;
  return (
    <>
      <PageHeader
        title="Dokumente"
        description="Alles, was in Paperless liegt. Suche durchsucht Titel und erkannten Text."
      />
      <DocumentFilters list={list} />
      {von && bis && von > bis ? (
        <ErrorState title="Zeitraum prüfen" error={new Error("„Datum von“ liegt nach „Datum bis“.")} />
      ) : (
        <Results list={list} />
      )}
    </>
  );
}

function Results({ list }: { list: ListState }) {
  const documents = useDocuments(list.query);
  const data = documents.data;
  const intro = useIntroOnce(Boolean(data && data.results.length > 0));

  if (documents.isPending) return <LoadingState label="Dokumente werden geladen" />;
  if (documents.isError) {
    return (
      <ErrorState
        title="Die Dokumente konnten nicht geladen werden"
        error={documents.error}
        onRetry={() => void documents.refetch()}
      />
    );
  }
  if (documents.data.results.length === 0) return <NoResults list={list} count={documents.data.count} />;
  return (
    <div className={cn("transition-opacity duration-150", documents.isPlaceholderData && "opacity-60")}>
      <DocumentTable sections={toSections(documents.data, list.grouping)} intro={intro} address={list.address} />
      <Pager data={documents.data} onPage={(page) => list.setParam("seite", String(page))} />
    </div>
  );
}

function NoResults({ list, count }: { list: ListState; count: number }) {
  // Seite hinter dem Ende, z. B. nach dem Löschen oder aus einer alten Adresse
  if (count > 0) {
    return (
      <EmptyState
        title="Diese Seite gibt es nicht mehr"
        action={
          <Button variant="outline" size="sm" onClick={() => list.setParam("seite", "")}>
            Zur ersten Seite
          </Button>
        }
      />
    );
  }
  if (list.query.q || Object.values(list.filters).some(Boolean)) {
    return (
      <EmptyState
        title="Keine Treffer"
        action={
          <Button variant="outline" size="sm" onClick={list.reset}>
            <X className="h-3.5 w-3.5" aria-hidden="true" />
            Filter zurücksetzen
          </Button>
        }
      >
        Zu dieser Suche und diesen Filtern gibt es kein Dokument.
      </EmptyState>
    );
  }
  return (
    <EmptyState
      title="Noch keine Dokumente"
      action={
        <Button asChild size="sm">
          <Link to="/hochladen">Erstes Dokument hochladen</Link>
        </Button>
      }
    >
      In Paperless liegt noch nichts.
    </EmptyState>
  );
}
