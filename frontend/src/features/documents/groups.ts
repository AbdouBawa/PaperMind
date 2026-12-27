/** Teilt die Dokumente einer Seite in ihre Gruppen auf. */

import type { DocumentGrouping, DocumentItem, DocumentPage } from "./types";

const MONTH_FORMAT = new Intl.DateTimeFormat("de-DE", { month: "long", year: "numeric" });
const MISSING: Record<DocumentGrouping, string> = { type: "ohne Typ", person: "ohne Person", month: "ohne Datum" };

export interface GroupSection {
  key: string;
  /** `null`: Die Liste ist nicht gruppiert */
  title: string | null;
  /** „12“ oder „5 von 12“, wenn die Gruppe über mehrere Seiten geht */
  amount: string;
  documents: DocumentItem[];
  /** Platz des ersten Dokuments auf der Seite */
  start: number;
}

function groupName(value: string | null, grouping: DocumentGrouping): string {
  if (value === null) return MISSING[grouping];
  const month = /^(\d{4})-(\d{2})$/.exec(value);
  return month ? MONTH_FORMAT.format(new Date(Number(month[1]), Number(month[2]) - 1)) : value;
}

export function toSections(page: DocumentPage, grouping: DocumentGrouping | ""): GroupSection[] {
  if (page.groups.length === 0 || grouping === "") {
    return [{ key: "alle", title: null, amount: "", documents: page.results, start: 0 }];
  }
  let start = 0;
  return page.groups.map((group) => {
    const section = {
      key: group.value ?? "",
      title: groupName(group.value, grouping) + (group.continued ? " (Fortsetzung)" : ""),
      amount: group.on_page < group.count ? `${group.on_page} von ${group.count}` : String(group.count),
      documents: page.results.slice(start, start + group.on_page),
      start,
    };
    start += group.on_page;
    return section;
  });
}
