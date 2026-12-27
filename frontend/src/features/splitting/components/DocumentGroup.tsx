import { Link2, Scissors } from "lucide-react";
import { useEffect, useRef } from "react";
import { Button } from "@/components/ui/button";
import { pageRange } from "@/features/splitting/groups";
import type { Stack } from "@/features/splitting/types";
import { PageImage } from "./PageImage";

interface DocumentGroupProps {
  stack: Stack;
  number: number;
  pages: number[];
  /** Zuletzt verschobene Seite, ihr Knopf bekommt den Fokus zurück */
  moved: number | null;
  onToggle: (page: number) => void;
}

/** Ein Kasten je Dokument mit seinen Seiten. Unter jeder Seite steht in Worten, was ein Klick tut. */
export function DocumentGroup({ stack, number, pages, moved, onToggle }: DocumentGroupProps) {
  return (
    <li aria-label={`Dokument ${number}`} className="rounded-[10px] border border-line-strong bg-surface p-4">
      <p className="mb-3">
        <span className="font-serif text-[1.125rem] font-medium">Dokument {number}</span>
        <span className="num ml-2 text-[0.867rem] text-muted">{pageRange(pages)}</span>
      </p>
      <ul className="grid grid-cols-2 gap-x-4 gap-y-5 sm:grid-cols-4 lg:grid-cols-5">
        {pages.map((page, index) => (
          <li key={page}>
            <PageImage stack={stack} page={page} />
            {page > 1 && (
              <PageButton page={page} first={index === 0} focus={page === moved} onClick={() => onToggle(page)} />
            )}
          </li>
        ))}
      </ul>
    </li>
  );
}

interface PageButtonProps {
  page: number;
  /** Erste Seite ihres Dokuments */
  first: boolean;
  focus: boolean;
  onClick: () => void;
}

function PageButton({ page, first, focus, onClick }: PageButtonProps) {
  const button = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (focus) button.current?.focus();
  }, [focus]);
  const Icon = first ? Link2 : Scissors;
  const label = first ? "Gehört zum Dokument davor" : "Hier beginnt ein neues";
  return (
    <Button
      ref={button}
      variant="outline"
      aria-label={`${label}: Seite ${page}`}
      className="mt-2 h-auto min-h-11 w-full gap-1.5 whitespace-normal px-2 py-1.5 text-[0.8rem] font-medium leading-tight"
      onClick={onClick}
    >
      <Icon className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      {label}
    </Button>
  );
}
