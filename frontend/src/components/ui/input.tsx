/** Eingabefeld von shadcn/ui im Stil „Karteikarte“. */

import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

export function Input({ className, ...props }: ComponentProps<"input">) {
  return (
    <input
      data-slot="input"
      className={cn(
        "h-11 w-full min-w-0 rounded-lg border border-line-strong bg-field px-3.5 text-[0.933rem] text-ink",
        "placeholder:text-faint transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
