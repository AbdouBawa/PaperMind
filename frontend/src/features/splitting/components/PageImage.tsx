import { cn } from "@/lib/cn";
import { pageImageUrl } from "@/features/splitting/api";
import type { Stack } from "@/features/splitting/types";

/** Eine Seite als kleines Bild, ein Klick zeigt sie groß. */
export function PageImage({ stack, page }: { stack: Stack; page: number }) {
  const blank = stack.blank.includes(page);
  return (
    <figure>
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
            "aspect-[1/1.414] w-full border border-line bg-white object-contain transition-colors hover:border-ink",
            blank && "opacity-50",
          )}
        />
      </a>
      <figcaption className="num mt-1 text-[0.8rem] text-muted">
        Seite {page}
        {blank && " · leer"}
      </figcaption>
    </figure>
  );
}
