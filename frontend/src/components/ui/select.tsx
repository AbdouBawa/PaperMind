/** Auswahlmenü von shadcn/ui (Radix Select), nur die benutzten Teile. */

import { Check, ChevronDown } from "lucide-react";
import { Select as SelectPrimitive } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

export const Select = SelectPrimitive.Root;

export function SelectTrigger({ className, children, ...props }: ComponentProps<typeof SelectPrimitive.Trigger>) {
  return (
    <SelectPrimitive.Trigger
      data-slot="select-trigger"
      className={cn(
        "group flex h-11 w-full items-center justify-between gap-2 rounded-lg border border-line-strong bg-field pl-3.5 pr-3 text-left text-[0.933rem] text-ink",
        "transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50 data-[state=open]:border-accent",
        className,
      )}
      {...props}
    >
      <span className="truncate">{children}</span>
      <SelectPrimitive.Icon asChild>
        <ChevronDown
          className="h-4 w-4 shrink-0 text-muted transition-transform duration-200 ease-(--pm-spring) group-data-[state=open]:rotate-180"
          strokeWidth={2}
          aria-hidden="true"
        />
      </SelectPrimitive.Icon>
    </SelectPrimitive.Trigger>
  );
}

export function SelectContent({ className, children, ...props }: ComponentProps<typeof SelectPrimitive.Content>) {
  return (
    <SelectPrimitive.Portal>
      <SelectPrimitive.Content
        data-slot="select-content"
        position="popper"
        sideOffset={6}
        collisionPadding={12}
        className={cn(
          "menu-in z-50 max-h-(--radix-select-content-available-height) w-(--radix-select-trigger-width) min-w-44 overflow-hidden",
          "rounded-xl border border-line-strong bg-pop text-ink shadow-[0_12px_28px_rgb(25_40_20/0.28)]",
          className,
        )}
        {...props}
      >
        <SelectPrimitive.Viewport className="max-h-64 p-1">{children}</SelectPrimitive.Viewport>
      </SelectPrimitive.Content>
    </SelectPrimitive.Portal>
  );
}

export function SelectItem({ className, children, ...props }: ComponentProps<typeof SelectPrimitive.Item>) {
  return (
    <SelectPrimitive.Item
      data-slot="select-item"
      className={cn(
        "flex min-h-11 cursor-pointer select-none items-center justify-between gap-3 rounded-lg px-3 text-[0.933rem] outline-none md:min-h-9",
        "data-[highlighted]:bg-accent-soft data-[state=checked]:font-semibold",
        className,
      )}
      {...props}
    >
      <SelectPrimitive.ItemText>{children}</SelectPrimitive.ItemText>
      <SelectPrimitive.ItemIndicator>
        <Check className="h-4 w-4 shrink-0 text-accent" strokeWidth={2.25} aria-hidden="true" />
      </SelectPrimitive.ItemIndicator>
    </SelectPrimitive.Item>
  );
}
