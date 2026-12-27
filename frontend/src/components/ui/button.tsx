/** Knopf von shadcn/ui, Farben und Maße im Stil „Karteikarte“. */

import { type VariantProps, cva } from "class-variance-authority";
import { Slot } from "radix-ui";
import type { ComponentProps } from "react";
import { cn } from "@/lib/cn";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 rounded-lg font-semibold whitespace-nowrap " +
    "transition-[background-color,color,transform] duration-150 ease-(--pm-spring) active:scale-95 motion-reduce:active:scale-100 " +
    "disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100",
  {
    variants: {
      variant: {
        default: "bg-accent text-on-accent hover:bg-accent-strong disabled:hover:bg-accent",
        outline: "border border-line-strong text-ink hover:bg-raised disabled:hover:bg-transparent",
        ghost: "text-muted hover:bg-raised hover:text-ink disabled:hover:bg-transparent disabled:hover:text-muted",
        link: "text-accent underline underline-offset-4 hover:text-accent-strong",
      },
      size: {
        default: "h-11 px-5 text-[0.933rem]",
        sm: "h-11 px-3.5 text-[0.9rem] md:h-9",
        inline: "font-normal",
        icon: "h-11 w-11 shrink-0 md:h-9 md:w-9",
      },
    },
    defaultVariants: { variant: "default", size: "default" },
  },
);

interface ButtonProps extends ComponentProps<"button">, VariantProps<typeof buttonVariants> {
  /** Aussehen auf das Kind übertragen, z. B. auf einen Link */
  asChild?: boolean;
}

export function Button({ className, variant, size, asChild = false, type = "button", ...props }: ButtonProps) {
  const classes = cn(buttonVariants({ variant, size }), className);
  if (asChild) return <Slot.Root data-slot="button" className={classes} {...props} />;
  return <button data-slot="button" type={type} className={classes} {...props} />;
}
