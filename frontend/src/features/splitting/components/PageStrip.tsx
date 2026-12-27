import { Link2, Scissors } from "lucide-react";
import { cn } from "@/lib/cn";
import { pageImageUrl } from "@/features/splitting/api";
import type { Stack } from "@/features/splitting/types";

interface PageStripProps {
  stack: Stack;
  /** Seiten, mit denen ein neues Dokument beginnt (ohne Seite 1) */
  starts: ReadonlySet<number>;
  onToggle: (page: number) => void;
}

/** Alle Seiten nebeneinander. Der Knopf zwischen zwei Seiten setzt oder entfernt eine Trennung. */
export function PageStrip({ stack, starts, onToggle }: PageStripProps) {
  const pages = Array.from({ length: stack.pages }, (_, index) => index + 1);
  const unsure = new Map(stack.starts.filter((start) => !start.sure).map((start) => [start.page, start.reason]));
  // Laufende Nummer des Dokuments, zu dem eine Seite gehört
  const documentOf = (page: number) => 1 + [...starts].filter((start) => start <= page).length;
  return (
    <ol className="flex flex-wrap items-stretch gap-y-6">
      {pages.map((page) => (
        <li key={page} className="flex items-stretch">
          {page > 1 && (
            <Divider page={page} split={starts.has(page)} unsure={unsure.get(page)} onToggle={() => onToggle(page)} />
          )}
          <figure className="w-28 sm:w-40">
            <a
              href={pageImageUrl(stack.upload_id, page)}
              target="_blank"
              rel="noreferrer"
              title={`Seite ${page} groß ansehen`}
            >
              <img
                src={pageImageUrl(stack.upload_id, page)}
                alt={`Seite ${page}`}
                loading="lazy"
                className={cn(
                  "aspect-[1/1.414] w-full border border-line bg-white object-contain",
                  stack.blank.includes(page) && "opacity-50",
                )}
              />
            </a>
            <figcaption className="num mt-1.5 text-[0.8rem] text-muted">
              Seite {page}
              {stack.blank.includes(page) ? " · leer" : ` · Dokument ${documentOf(page)}`}
            </figcaption>
          </figure>
        </li>
      ))}
    </ol>
  );
}

interface DividerProps {
  page: number;
  split: boolean;
  /** Grund, wenn die KI hier unsicher ist */
  unsure?: string;
  onToggle: () => void;
}

function Divider({ page, split, unsure, onToggle }: DividerProps) {
  const Icon = split ? Scissors : Link2;
  return (
    <button
      type="button"
      aria-pressed={split}
      aria-label={`Vor Seite ${page} trennen${unsure ? ", unsicher" : ""}`}
      title={unsure}
      onClick={onToggle}
      className={cn(
        "mx-1 mb-6 flex w-11 cursor-pointer flex-col items-center justify-center gap-1.5 rounded-lg text-[0.75rem] text-muted transition-colors duration-150 hover:bg-surface",
        split && "bg-surface font-medium text-ink",
        unsure && "text-warn outline-2 outline-dashed outline-warn",
      )}
    >
      <span className={cn("w-px flex-1", split ? "bg-ink" : "bg-transparent")} />
      <Icon className="h-4 w-4" aria-hidden="true" />
      <span aria-hidden="true">{unsure ? "unsicher" : split ? "getrennt" : "zusammen"}</span>
      <span className={cn("w-px flex-1", split ? "bg-ink" : "bg-transparent")} />
    </button>
  );
}
