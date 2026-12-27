/** Seiten zu Dokumenten zusammenfassen. */

import type { Stack } from "./types";

/** Seiten je Dokument. ``starts``: Seiten, mit denen ein neues Dokument beginnt (ohne Seite 1). */
export function toGroups(pages: number, starts: ReadonlySet<number>): number[][] {
  const groups: number[][] = [];
  for (let page = 1; page <= pages; page += 1) {
    const last = groups.at(-1);
    if (last && !starts.has(page)) last.push(page);
    else groups.push([page]);
  }
  return groups;
}

/** So viele Dokumente legt das Backend an: Aus lauter leeren Seiten wird keins. */
export const countDocuments = (stack: Stack, groups: number[][]) =>
  groups.filter((group) => group.some((page) => !stack.blank.includes(page))).length;

/** „Seite 3“ oder „Seite 3 bis 7“ */
export const pageRange = (group: number[]) =>
  group.length === 1 ? `Seite ${group[0]}` : `Seite ${group[0]} bis ${group.at(-1)}`;
