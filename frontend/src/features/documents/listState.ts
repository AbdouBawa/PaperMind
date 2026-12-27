/**
 * Zustand der Dokumentliste. Filter, Sortierung und Seite stehen in der Adresse, damit „Zurück“ dieselbe Liste zeigt.
 * Die Gruppierung ist eine Gewohnheit, die merkt sich der Browser.
 */

import { useEffect, useEffectEvent, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useDebouncedValue } from "@/hooks/useDebouncedValue";
import type { DocumentGrouping, DocumentQuery, DocumentSort } from "./types";

export const PAGE_SIZE = 20;
/** Steht in der Adresse statt einer Person oder eines Absenders: Dokumente ohne diese Angabe */
export const WITHOUT = "ohne-angabe";

export const SORT_OPTIONS: Array<{ value: DocumentSort; label: string }> = [
  { value: "-created", label: "Datum, neueste zuerst" },
  { value: "created", label: "Datum, älteste zuerst" },
  { value: "-added", label: "Zuletzt hinzugefügt" },
  { value: "title", label: "Titel A–Z" },
  { value: "-title", label: "Titel Z–A" },
];

export const GROUP_OPTIONS: Array<{ value: DocumentGrouping | ""; label: string }> = [
  { value: "", label: "Nicht gruppieren" },
  { value: "type", label: "Nach Typ" },
  { value: "person", label: "Nach Person" },
  { value: "month", label: "Nach Monat" },
];

export type FilterKey = "typ" | "person" | "absender" | "von" | "bis";
export const FILTER_KEYS: FilterKey[] = ["person", "absender", "typ", "von", "bis"];

const GROUPING_KEY = "papermind.gruppierung";

function storedGrouping(): DocumentGrouping | "" {
  const stored = localStorage.getItem(GROUPING_KEY);
  return GROUP_OPTIONS.find((option) => option.value === stored)?.value ?? "";
}

function toQuery(params: URLSearchParams, grouping: DocumentGrouping | ""): DocumentQuery {
  const get = (key: string) => params.get(key) ?? undefined;
  const person = get("person");
  const sender = get("absender");
  return {
    q: get("q"),
    type: get("typ"),
    // Unlesbares findet nichts, statt still alle zu zeigen
    person_id: person && person !== WITHOUT ? Number(person) || 0 : undefined,
    without_person: person === WITHOUT || undefined,
    sender: sender === WITHOUT ? undefined : sender,
    without_sender: sender === WITHOUT || undefined,
    date_from: get("von"),
    date_to: get("bis"),
    sort: SORT_OPTIONS.find((option) => option.value === get("sort"))?.value ?? "-created",
    group: grouping || undefined,
    page: Math.max(1, Number(get("seite")) || 1),
    page_size: PAGE_SIZE,
  };
}

/** Suchfeld: Die Eingabe kommt verzögert in die Adresse, damit nicht jeder Tastendruck sucht. */
function useSearchText(inAddress: string, apply: (text: string) => void) {
  const [text, setText] = useState(inAddress);
  const debounced = useDebouncedValue(text);
  const applySearch = useEffectEvent((next: string) => {
    if (next !== inAddress) apply(next);
  });
  // Nur auf neue Eingaben reagieren, nicht auf die Adresse: Sonst überschriebe „Zurück“ sich selbst
  useEffect(() => {
    applySearch(debounced);
  }, [debounced]);

  // Hat jemand anders die Adresse geändert (Zurücksetzen, Klick auf den Reiter), folgt das Feld
  const [seen, setSeen] = useState(inAddress);
  if (inAddress !== seen) {
    setSeen(inAddress);
    if (inAddress !== debounced) setText(inAddress);
  }
  return [text, setText] as const;
}

export function useListState() {
  const [params, setParams] = useSearchParams();
  const [grouping, setGrouping] = useState(storedGrouping);
  const query = toQuery(params, grouping);

  /** Setzt einen Wert in der Adresse und springt dabei zurück auf Seite 1. Leer entfernt ihn. */
  function setParam(key: FilterKey | "q" | "sort" | "seite", value: string) {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "seite") next.delete("seite");
    setParams(next, { replace: true });
  }

  const [searchText, setSearchText] = useSearchText(query.q ?? "", (text) => setParam("q", text));

  function changeGrouping(value: DocumentGrouping | "") {
    localStorage.setItem(GROUPING_KEY, value);
    setGrouping(value);
    setParam("seite", "");
  }

  return {
    query,
    filters: { ...emptyFilters(), ...Object.fromEntries(FILTER_KEYS.map((key) => [key, params.get(key) ?? ""])) },
    address: params.size > 0 ? `/dokumente?${params.toString()}` : "/dokumente",
    grouping,
    changeGrouping,
    setParam,
    searchText,
    setSearchText,
    reset: () => setParams(new URLSearchParams(), { replace: true }),
  };
}

const emptyFilters = (): Record<FilterKey, string> => ({ typ: "", person: "", absender: "", von: "", bis: "" });

export type ListState = ReturnType<typeof useListState>;

/** Adresse der Liste, aus der ein Dokument geöffnet wurde (`state` des Links), sonst `null`. */
export function listAddress(state: unknown): string | null {
  const list = state && typeof state === "object" && "list" in state ? state.list : null;
  return typeof list === "string" ? list : null;
}
