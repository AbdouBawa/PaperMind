/**
 * Dokumente: Liste aus Paperless mit Suche, Filtern, Sortierung und Blättern.
 * Der Zustand steht in der Adresszeile, damit „Zurück“ aus der Detailansicht
 * wieder dieselbe Liste zeigt.
 */

import { ChevronLeft, ChevronRight, Search, X } from "lucide-react";
import { useEffect, useEffectEvent, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { DatePicker } from "@/components/ui/DatePicker";
import { Dropdown } from "@/components/ui/Dropdown";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { staggerProps, useIntroOnce } from "@/components/ui/motion";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/states";
import { DocumentListItem } from "@/features/documents/components/DocumentListItem";
import { Thumb } from "@/features/documents/components/Thumb";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";
import { useDocumentTypes, useDocuments } from "./queries";
import type { DocumentQuery, DocumentSort } from "./types";

const PAGE_SIZE = 20;

const SORT_OPTIONS: Array<{ value: DocumentSort; label: string }> = [
  { value: "-created", label: "Datum, neueste zuerst" },
  { value: "created", label: "Datum, älteste zuerst" },
  { value: "-added", label: "Zuletzt hinzugefügt" },
  { value: "title", label: "Titel A–Z" },
  { value: "-title", label: "Titel Z–A" },
];

function isSort(value: string | null): value is DocumentSort {
  return SORT_OPTIONS.some((option) => option.value === value);
}

export function DocumentsPage() {
  const [params, setParams] = useSearchParams();
  const navigate = useNavigate();
  const types = useDocumentTypes();

  const sortParam = params.get("sort");
  const query: DocumentQuery = {
    q: params.get("q") ?? undefined,
    type: params.get("typ") ?? undefined,
    date_from: params.get("von") ?? undefined,
    date_to: params.get("bis") ?? undefined,
    sort: isSort(sortParam) ? sortParam : "-created",
    page: Math.max(1, Number(params.get("seite")) || 1),
    page_size: PAGE_SIZE,
  };

  // Die Sucheingabe wird verzögert in die Adresse übernommen, damit nicht jeder Tastendruck sucht
  const [searchText, setSearchText] = useState(query.q ?? "");
  const debouncedSearch = useDebouncedValue(searchText);
  // Nur auf neue Eingaben reagieren, nicht auf die Adresse: Sonst überschriebe „Zurück“ sich selbst
  const applySearch = useEffectEvent((text: string) => {
    if (text !== (params.get("q") ?? "")) setParam("q", text);
  });
  useEffect(() => {
    applySearch(debouncedSearch);
  }, [debouncedSearch]);

  /** Setzt einen Filter und springt dabei zurück auf Seite 1. */
  function setParam(key: string, value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "seite") next.delete("seite");
    setParams(next, { replace: true });
  }

  const documents = useDocuments(query);
  const data = documents.data;
  const intro = useIntroOnce(Boolean(data && data.results.length > 0));
  const hasFilter = Boolean(query.q || query.type || query.date_from || query.date_to);
  const invalidRange = Boolean(query.date_from && query.date_to && query.date_from > query.date_to);
  const pageCount = data ? Math.max(1, Math.ceil(data.count / PAGE_SIZE)) : 1;
  const first = data && data.count > 0 ? (data.page - 1) * PAGE_SIZE + 1 : 0;
  const last = data ? Math.min(data.page * PAGE_SIZE, data.count) : 0;

  function resetFilters() {
    setSearchText("");
    setParams(new URLSearchParams(), { replace: true });
  }

  return (
    <>
      <PageHeader
        title="Dokumente"
        description="Alles, was in Paperless liegt. Suche durchsucht Titel und erkannten Text."
      />

      <form
        role="search"
        aria-label="Dokumente filtern"
        onSubmit={(event) => event.preventDefault()}
        className="mb-6 grid grid-cols-2 gap-x-3 gap-y-4 lg:grid-cols-[minmax(0,1fr)_11rem_9.5rem_9.5rem_14.5rem]"
      >
        <div className="col-span-2 lg:col-span-1">
          <Label htmlFor="suche">Suche</Label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-faint"
              aria-hidden="true"
            />
            <Input
              id="suche"
              type="search"
              placeholder="Titel oder Inhalt"
              value={searchText}
              onChange={(event) => setSearchText(event.target.value)}
              className="pl-9"
            />
          </div>
        </div>
        <div className="col-span-2 sm:col-span-1">
          <Label htmlFor="typ">Typ</Label>
          <Dropdown
            id="typ"
            label="Typ"
            value={query.type ?? ""}
            options={[
              { value: "", label: "Alle Typen" },
              ...(types.data?.types.map((entry) => ({ value: entry.name, label: entry.name })) ?? []),
            ]}
            onChange={(value) => setParam("typ", value)}
          />
        </div>
        <div>
          <Label htmlFor="von">Datum von</Label>
          <DatePicker
            id="von"
            label="Datum von"
            value={query.date_from ?? ""}
            max={query.date_to}
            onChange={(value) => setParam("von", value)}
          />
        </div>
        <div>
          <Label htmlFor="bis">Datum bis</Label>
          <DatePicker
            id="bis"
            label="Datum bis"
            alignEnd
            value={query.date_to ?? ""}
            min={query.date_from}
            onChange={(value) => setParam("bis", value)}
          />
        </div>
        <div className="col-span-2 sm:col-span-1">
          <Label htmlFor="sortierung">Sortierung</Label>
          <Dropdown
            id="sortierung"
            label="Sortierung"
            value={query.sort ?? "-created"}
            options={SORT_OPTIONS}
            onChange={(value) => setParam("sort", value)}
          />
        </div>
      </form>

      {invalidRange ? (
        <ErrorState title="Zeitraum prüfen" error={new Error("„Datum von“ liegt nach „Datum bis“.")} />
      ) : documents.isPending ? (
        <LoadingState label="Dokumente werden geladen" />
      ) : documents.isError ? (
        <ErrorState
          title="Die Dokumente konnten nicht geladen werden"
          error={documents.error}
          onRetry={() => void documents.refetch()}
        />
      ) : data && data.results.length === 0 ? (
        hasFilter ? (
          <EmptyState
            title="Keine Treffer"
            action={
              <Button variant="outline" size="sm" onClick={resetFilters}>
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                Filter zurücksetzen
              </Button>
            }
          >
            Zu dieser Suche und diesen Filtern gibt es kein Dokument.
          </EmptyState>
        ) : (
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
        )
      ) : (
        data && (
          <div className={cn("transition-opacity duration-150", documents.isPlaceholderData && "opacity-60")}>
            {/* Ab mittlerer Breite eine Tabelle, darunter eine Liste mit denselben Angaben */}
            <table className="hidden w-full border-collapse text-left md:table">
              <thead>
                <tr className="border-b border-line-strong">
                  <th scope="col" className="label w-14 py-2 font-medium">
                    <span className="sr-only">Vorschau</span>
                  </th>
                  <th scope="col" className="label py-2 font-medium">
                    Titel
                  </th>
                  <th scope="col" className="label w-44 py-2 font-medium">
                    Typ
                  </th>
                  <th scope="col" className="label w-56 py-2 font-medium">
                    Absender
                  </th>
                  <th scope="col" className="label w-28 py-2 text-right font-medium">
                    Datum
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.results.map((document, index) => (
                  <tr
                    key={document.id}
                    {...staggerProps(intro, index)}
                    onClick={() => void navigate(`/dokumente/${document.id}`)}
                    className={cn(
                      "cursor-pointer border-b border-line transition-colors duration-150 hover:bg-surface",
                      intro && "stagger-in",
                    )}
                  >
                    <td className="py-2.5 pr-3">
                      <Thumb documentId={document.id} />
                    </td>
                    <td className="max-w-0 py-2.5 pr-4">
                      <Link
                        to={`/dokumente/${document.id}`}

                        onClick={(event) => event.stopPropagation()}
                        className="block truncate font-medium hover:text-accent"
                      >
                        {document.title}
                      </Link>
                      <span className="num block truncate text-[0.8rem] text-faint">
                        {document.original_file_name ?? "–"}
                      </span>
                    </td>
                    <td className="py-2.5 pr-4 text-muted">{document.document_type ?? "–"}</td>
                    <td className="max-w-0 truncate py-2.5 pr-4 text-muted">{document.correspondent ?? "–"}</td>
                    <td className="num py-2.5 text-right text-[0.867rem] text-muted">{formatDate(document.created)}</td>
                  </tr>
                ))}
              </tbody>
            </table>

            <ul className="border-t border-line-strong md:hidden">
              {data.results.map((document, index) => (
                <DocumentListItem key={document.id} document={document} intro={intro} index={index} />
              ))}
            </ul>

            <nav aria-label="Seiten" className="mt-5 flex items-center justify-between gap-4">
              <p className="num text-[0.867rem] text-muted">
                {first}–{last} von {data.count}
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  disabled={data.page <= 1}
                  onClick={() => setParam("seite", String(data.page - 1))}
                >
                  <ChevronLeft className="h-4 w-4" aria-hidden="true" />
                  Zurück
                </Button>
                <span className="num px-1 text-[0.867rem] text-muted">
                  {data.page} / {pageCount}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={data.page >= pageCount}
                  onClick={() => setParam("seite", String(data.page + 1))}
                >
                  Weiter
                  <ChevronRight className="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
            </nav>
          </div>
        )
      )}
    </>
  );
}
