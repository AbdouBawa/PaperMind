/** Suche und Filter. Am Handy liegen die Filter hinter einem Knopf, gesetzte bleiben als Marken sichtbar. */

import { Search, SlidersHorizontal, X } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Dialog, DialogClose, DialogContent, DialogFooter } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { describeFilters, useFilterOptions } from "@/features/documents/filterOptions";
import type { ListState } from "@/features/documents/listState";
import { FilterFields, OrderFields } from "./FilterFields";

export function DocumentFilters({ list }: { list: ListState }) {
  const [open, setOpen] = useState(false);
  const options = useFilterOptions(list.filters);
  const active = describeFilters(list.filters, options);

  return (
    <form
      role="search"
      aria-label="Dokumente filtern"
      onSubmit={(event) => event.preventDefault()}
      className="mb-6 flex flex-col gap-4"
    >
      <div className="flex items-end gap-3">
        <div className="min-w-0 flex-1">
          <Label htmlFor="suche">In dieser Liste suchen</Label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-faint"
              aria-hidden="true"
            />
            <Input
              id="suche"
              type="search"
              placeholder="Titel oder Inhalt"
              value={list.searchText}
              onChange={(event) => list.setSearchText(event.target.value)}
              className="pl-9"
            />
          </div>
        </div>
        <Button variant="outline" className="px-3.5 md:hidden" onClick={() => setOpen(true)}>
          <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
          Filter
        </Button>
        <div className="hidden w-80 grid-cols-2 gap-3 md:grid lg:w-[26rem]">
          <OrderFields list={list} idPrefix="" />
        </div>
      </div>

      <div className="hidden gap-3 md:grid md:grid-cols-3 lg:grid-cols-5">
        <FilterFields list={list} options={options} idPrefix="" />
      </div>

      {active.length > 0 && (
        <ul aria-label="Gesetzte Filter" className="flex flex-wrap gap-2 md:hidden">
          {active.map(({ key, label }) => (
            <li key={key} className="max-w-full">
              <Button
                variant="outline"
                size="sm"
                aria-label={`Filter entfernen: ${label}`}
                className="max-w-full"
                onClick={() => list.setParam(key, "")}
              >
                <span className="truncate">{label}</span>
                <X className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              </Button>
            </li>
          ))}
        </ul>
      )}

      <Dialog open={open} onOpenChange={setOpen}>
        <DialogContent title="Filtern und sortieren">
          <div className="grid grid-cols-2 gap-x-3 gap-y-4">
            <FilterFields list={list} options={options} idPrefix="blatt-" />
            <OrderFields list={list} idPrefix="blatt-" />
          </div>
          <DialogFooter>
            <DialogClose asChild>
              <Button>Dokumente anzeigen</Button>
            </DialogClose>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </form>
  );
}
