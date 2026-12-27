/** Aufklappfläche von shadcn/ui (Radix Popover). */

import { Popover as PopoverPrimitive } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

export const Popover = PopoverPrimitive.Root;
export const PopoverTrigger = PopoverPrimitive.Trigger;

export function PopoverContent({ className, ...props }: ComponentProps<typeof PopoverPrimitive.Content>) {
  return (
    <PopoverPrimitive.Portal>
      <PopoverPrimitive.Content
        data-slot="popover-content"
        align="start"
        sideOffset={6}
        collisionPadding={12}
        className={cn(
          "menu-in z-50 rounded-xl border border-line-strong bg-pop text-ink shadow-[0_12px_28px_rgb(25_40_20/0.28)]",
          className,
        )}
        {...props}
      />
    </PopoverPrimitive.Portal>
  );
}
