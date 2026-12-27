/** Fehlermeldung von shadcn/ui im Stil „Karteikarte“. */

import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

export function Alert({ className, ...props }: ComponentProps<"div">) {
  return (
    <div
      data-slot="alert"
      role="alert"
      className={cn("rounded-lg border-l-2 border-danger bg-danger-soft px-4 py-3 text-[0.933rem]", className)}
      {...props}
    />
  );
}

export function AlertTitle({ className, ...props }: ComponentProps<"p">) {
  return (
    <p
      data-slot="alert-title"
      className={cn("flex items-center gap-2 text-base font-medium text-danger", className)}
      {...props}
    />
  );
}

export function AlertDescription({ className, ...props }: ComponentProps<"div">) {
  return <div data-slot="alert-description" className={cn("mt-1 text-ink", className)} {...props} />;
}
