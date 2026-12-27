/** Auswahl und Beschriftung der Filter. */

import type { DropdownOption } from "@/components/ui/Dropdown";
import { usePersons } from "@/features/persons/queries";
import { formatDate } from "@/lib/format";
import { FILTER_KEYS, type FilterKey, WITHOUT } from "./listState";
import { useDocumentTypes, useSenders } from "./queries";

type Options = Record<"typ" | "person" | "absender", DropdownOption[]>;

/** Steht in der Adresse etwas, das es nicht (mehr) gibt, bleibt es trotzdem als Auswahl sichtbar. */
function withCurrent(options: DropdownOption[], value: string, label: string): DropdownOption[] {
  return options.some((option) => option.value === value) ? options : [...options, { value, label }];
}

export function useFilterOptions(filters: Record<FilterKey, string>): Options {
  const types = useDocumentTypes().data?.types ?? [];
  const persons = usePersons();
  const senders = useSenders().data ?? [];
  return {
    typ: withCurrent(
      [{ value: "", label: "Alle Typen" }, ...types.map(({ name }) => ({ value: name, label: name }))],
      filters.typ,
      filters.typ,
    ),
    person: withCurrent(
      [
        { value: "", label: "Alle Personen" },
        ...(persons.data ?? []).map(({ id, name }) => ({ value: String(id), label: name })),
        { value: WITHOUT, label: "ohne Angabe" },
      ],
      filters.person,
      persons.isPending ? "…" : "Unbekannte Person",
    ),
    absender: withCurrent(
      [
        { value: "", label: "Alle Absender" },
        { value: WITHOUT, label: "ohne Angabe" },
        ...senders.map(({ name }) => ({ value: name, label: name })),
      ],
      filters.absender,
      filters.absender,
    ),
  };
}

/** Gesetzte Filter als kurze Texte für die Marken am Handy. */
export function describeFilters(filters: Record<FilterKey, string>, options: Options) {
  const chosen = (key: keyof Options) => options[key].find((option) => option.value === filters[key])?.label ?? "";
  const labels: Record<FilterKey, string> = {
    typ: chosen("typ"),
    person: filters.person === WITHOUT ? "ohne Person" : chosen("person"),
    absender: filters.absender === WITHOUT ? "ohne Absender" : chosen("absender"),
    von: `ab ${formatDate(filters.von)}`,
    bis: `bis ${formatDate(filters.bis)}`,
  };
  return FILTER_KEYS.filter((key) => filters[key] !== "").map((key) => ({ key, label: labels[key] }));
}
