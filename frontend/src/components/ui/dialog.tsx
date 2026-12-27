/** Dialogfenster von shadcn/ui (Radix Dialog) im Stil „Karteikarte“, am Handy unten angeheftet. */

import { X } from "lucide-react";
import { Dialog as DialogPrimitive } from "radix-ui";
import type { ComponentProps, ReactNode } from "react";
import { cn } from "@/lib/cn";
import { IconButton } from "./basics";

export const Dialog = DialogPrimitive.Root;
export const DialogClose = DialogPrimitive.Close;

interface DialogContentProps extends Omit<ComponentProps<typeof DialogPrimitive.Content>, "title"> {
  title: string;
  description?: ReactNode;
}

export function DialogContent({ title, description, className, children, ...props }: DialogContentProps) {
  return (
    <DialogPrimitive.Portal>
      <DialogPrimitive.Overlay className="fixed inset-0 z-40 bg-bg/60" />
      <DialogPrimitive.Content
        data-slot="dialog-content"
        // Ohne Beschreibung ausdrücklich keine, sonst warnt Radix
        {...(description ? {} : { "aria-describedby": undefined })}
        className={cn(
          "fade-in fixed inset-x-0 bottom-0 z-50 max-h-[92dvh] overflow-y-auto rounded-t-2xl bg-pop p-5 text-ink shadow-[0_12px_28px_rgb(25_40_20/0.28)]",
          "md:inset-x-auto md:bottom-auto md:left-1/2 md:top-1/2 md:w-full md:max-w-lg md:-translate-x-1/2 md:-translate-y-1/2 md:rounded-2xl md:p-6",
          className,
        )}
        {...props}
      >
        <div className="mb-4 flex items-start justify-between gap-3">
          <DialogPrimitive.Title className="font-serif text-[1.25rem] font-medium">{title}</DialogPrimitive.Title>
          <DialogPrimitive.Close asChild>
            <IconButton label="Schließen" className="-mr-2 -mt-1.5">
              <X className="h-4 w-4" aria-hidden="true" />
            </IconButton>
          </DialogPrimitive.Close>
        </div>
        {description && (
          <DialogPrimitive.Description asChild>
            <div className="mb-4 text-[0.933rem] text-muted">{description}</div>
          </DialogPrimitive.Description>
        )}
        {children}
      </DialogPrimitive.Content>
    </DialogPrimitive.Portal>
  );
}

/** Knopfreihe am Ende eines Dialogs. Am Handy stehen die Knöpfe untereinander, der wichtigste oben. */
export function DialogFooter({ className, ...props }: ComponentProps<"div">) {
  return <div className={cn("mt-6 flex flex-col-reverse gap-2 md:flex-row md:justify-end", className)} {...props} />;
}
