/** Kleine Zusammensetzungen: Knopf mit Symbol, Seitenkopf, Abschnittstitel. */

import type { ComponentProps, ReactNode } from "react";
import { Button } from "./button";

interface IconButtonProps extends Omit<ComponentProps<typeof Button>, "variant" | "size" | "asChild"> {
  /** Beschriftung für Screenreader und als Tooltip. Pflicht, weil nur ein Symbol sichtbar ist. */
  label: string;
}

export function IconButton({ label, ...props }: IconButtonProps) {
  return <Button variant="ghost" size="icon" aria-label={label} title={label} {...props} />;
}

interface PageHeaderProps {
  title: string;
  description?: ReactNode;
  actions?: ReactNode;
}

export function PageHeader({ title, description, actions }: PageHeaderProps) {
  return (
    <header className="relative mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        <h1 className="font-serif text-[1.75rem] font-medium leading-tight sm:text-[2.125rem]">{title}</h1>
        {description && <p className="mt-2 max-w-2xl text-[1rem] text-muted">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  );
}

/** Überschrift eines Abschnitts innerhalb einer Seite. */
export function SectionTitle({ children, aside }: { children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-4">
      <h2 className="font-serif text-[1.25rem] font-medium">{children}</h2>
      {aside}
    </div>
  );
}
