/** Grundbausteine der Oberfläche: Knöpfe, Eingaben, Seitenkopf. */

import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from "react";
import { cn } from "../lib/cn";

type ButtonVariant = "primary" | "secondary" | "ghost" | "danger";

const BUTTON_BASE =
  "inline-flex items-center justify-center gap-2 rounded-sm font-medium whitespace-nowrap " +
  "transition-colors duration-150 disabled:cursor-not-allowed disabled:opacity-45";

const BUTTON_VARIANTS: Record<ButtonVariant, string> = {
  primary: "bg-accent text-on-accent hover:bg-accent-strong disabled:hover:bg-accent",
  secondary: "border border-line-strong text-ink hover:bg-raised disabled:hover:bg-transparent",
  ghost: "text-muted hover:bg-raised hover:text-ink disabled:hover:bg-transparent disabled:hover:text-muted",
  danger: "border border-line-strong text-danger hover:bg-danger-soft",
};

const BUTTON_SIZES = {
  md: "h-10 px-4 text-[0.933rem]",
  sm: "h-8 px-3 text-[0.867rem]",
};

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: keyof typeof BUTTON_SIZES;
}

export function Button({ variant = "secondary", size = "md", className, type = "button", ...rest }: ButtonProps) {
  return (
    <button type={type} className={cn(BUTTON_BASE, BUTTON_VARIANTS[variant], BUTTON_SIZES[size], className)} {...rest} />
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
        "inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-sm text-muted",
        "transition-colors duration-150 hover:bg-raised hover:text-ink disabled:cursor-not-allowed disabled:opacity-40",
        className,
      )}
      {...rest}
    >
      {children}
    </button>
  );
}

export const FIELD_CLASS =
  "h-10 w-full rounded-sm border border-line-strong bg-bg px-3 text-[0.933rem] text-ink " +
  "placeholder:text-faint transition-colors duration-150 hover:border-faint disabled:cursor-not-allowed disabled:opacity-50";

export function TextInput({ className, ...rest }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={cn(FIELD_CLASS, className)} {...rest} />;
}

export function Select({ className, children, ...rest }: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={cn(FIELD_CLASS, "pr-8", className)} {...rest}>
      {children}
    </select>
  );
}

/** Beschriftung über einem Eingabefeld. */
export function FieldLabel({ htmlFor, children }: { htmlFor: string; children: ReactNode }) {
  return (
    <label htmlFor={htmlFor} className="label mb-1.5 block">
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
    <header className="mb-8 flex flex-wrap items-end justify-between gap-4 border-b border-line pb-6">
      <div className="min-w-0">
        <h1 className="text-[1.733rem] font-semibold leading-tight tracking-[-0.015em]">{title}</h1>
        {description && <p className="mt-1.5 max-w-2xl text-muted">{description}</p>}
      </div>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </header>
  );
}

/** Überschrift eines Abschnitts innerhalb einer Seite. */
export function SectionTitle({ children, aside }: { children: ReactNode; aside?: ReactNode }) {
  return (
    <div className="mb-3 flex items-baseline justify-between gap-4">
      <h2 className="text-[1.067rem] font-semibold tracking-[-0.005em]">{children}</h2>
      {aside}
    </div>
  );
}

/** Kennzeichnung für Bereiche, die in Meilenstein 1 nur Vorschau sind. */
export function PreviewNote({ children }: { children: ReactNode }) {
  return (
    <p className="flex items-start gap-3 border-l-2 border-accent bg-accent-soft px-4 py-3 text-[0.933rem] text-ink">
      <span className="label mt-0.5 shrink-0 !text-accent">Vorschau</span>
      <span>{children}</span>
    </p>
  );
}
