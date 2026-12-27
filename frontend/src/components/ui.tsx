/** Grundbausteine der Oberfläche: Knöpfe, Eingaben, Seitenkopf. */

import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";
import { cn } from "../lib/cn";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

const BUTTON_BASE =
  "inline-flex items-center justify-center gap-2 rounded-lg font-semibold whitespace-nowrap " +
  "transition-[background-color,color,transform] duration-150 ease-(--pm-spring) active:scale-95 motion-reduce:active:scale-100 " +
  "disabled:cursor-not-allowed disabled:opacity-45 disabled:active:scale-100";

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-accent text-on-accent hover:bg-accent-strong disabled:hover:bg-accent",
  secondary: "border border-line-strong text-ink hover:bg-raised disabled:hover:bg-transparent",
  ghost: "text-muted hover:bg-raised hover:text-ink disabled:hover:bg-transparent disabled:hover:text-muted",
  danger: "border border-line-strong text-danger hover:bg-danger-soft",
};

const BUTTON_SIZES = {
  md: "h-11 px-5 text-[0.933rem]",
  sm: "h-11 px-3.5 text-[0.9rem] md:h-9",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: keyof typeof BUTTON_SIZES;
}

export function Button({ variant = "secondary", size = "md", className, type = "button", ...rest }: ButtonProps) {
  return (
    <button
      type={type}
      className={cn(BUTTON_BASE, BUTTON_VARIANTS[variant], BUTTON_SIZES[size], className)}
      {...rest}
    />
  );
}

/** Klassen für Links, die wie Knöpfe aussehen sollen. */
export function buttonClass(variant: ButtonVariant = "secondary", size: keyof typeof BUTTON_SIZES = "md"): string {
  return cn(BUTTON_BASE, BUTTON_VARIANTS[variant], BUTTON_SIZES[size]);
}

interface IconButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  /** Beschriftung für Screenreader und als Tooltip. Pflicht, weil nur ein Symbol sichtbar ist. */
  label: string;
}

export function IconButton({ label, className, type = "button", children, ...rest }: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      className={cn(
        "inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-muted md:h-9 md:w-9",
        "transition-[background-color,color,transform] duration-150 ease-(--pm-spring) hover:bg-raised hover:text-ink active:scale-90 motion-reduce:active:scale-100 disabled:cursor-not-allowed disabled:opacity-40 disabled:active:scale-100",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
}

export const FIELD_CLASS =
  "h-11 w-full rounded-lg border border-line-strong bg-field px-3.5 text-[0.933rem] text-ink " +
  "placeholder:text-faint transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50";

export function TextInput({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(FIELD_CLASS, className)} {...rest} />;
}

/** Beschriftung über einem Eingabefeld. */
export function FieldLabel({ htmlFor, children }: { htmlFor: string; children: ReactNode }) {
  return (
    <label htmlFor={htmlFor} className="mb-1.5 block text-[0.933rem] text-muted">
      {children}
    </label>
  );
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

/** Kennzeichnung für Bereiche, die in Meilenstein 1 nur Vorschau sind. */
export function PreviewNote({ children }: { children: ReactNode }) {
  return (
    <p className="flex items-start gap-3 rounded-lg border-l-2 border-accent bg-accent-soft px-4 py-3 text-[0.933rem] text-ink">
      <span className="mt-0.5 shrink-0 text-[0.933rem] font-semibold">Vorschau</span>
      <span>{children}</span>
    </p>
  );
}
