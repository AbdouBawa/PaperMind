/** Einheitliche Leer-, Lade- und Fehlerzustände für alle Seiten. */

import { AlertTriangle, LoaderCircle, RotateCw } from "lucide-react";
import type { ReactNode } from "react";
import { errorMessage } from "@/lib/apiClient";
import { cn } from "@/lib/cn";
import { Button } from "./basics";

export function LoadingState({ label = "Wird geladen", className }: { label?: string; className?: string }) {
  return (
    <div role="status" className={cn("fade-in-late flex items-center gap-3 py-10 text-muted", className)}>
      <LoaderCircle className="h-4 w-4 animate-spin" aria-hidden="true" />
      <span>{label} …</span>
    </div>
  );
}

interface ErrorStateProps {
  error: unknown;
  title?: string;
  onRetry?: () => void;
  className?: string;
}

export function ErrorState({ error, title = "Das hat nicht geklappt", onRetry, className }: ErrorStateProps) {
  return (
    <div role="alert" className={cn("rounded-lg border-l-2 border-danger bg-danger-soft px-4 py-4", className)}>
      <p className="flex items-center gap-2 font-medium text-danger">
        <AlertTriangle className="h-4 w-4 shrink-0" aria-hidden="true" />
        {title}
      </p>
      <p className="mt-1 text-[0.933rem] text-ink">{errorMessage(error)}</p>
      {onRetry && (
        <Button size="sm" className="mt-3" onClick={onRetry}>
          <RotateCw className="h-3.5 w-3.5" aria-hidden="true" />
          Erneut versuchen
        </Button>
      )}
    </div>
  );
}

interface EmptyStateProps {
  title: string;
  children?: ReactNode;
  action?: ReactNode;
  className?: string;
}

export function EmptyState({ title, children, action, className }: EmptyStateProps) {
  return (
    <div
      className={cn("rounded-[10px] border-[1.5px] border-dashed border-line-strong px-6 py-10 text-center", className)}
    >
      <p className="font-medium">{title}</p>
      {children && <p className="mx-auto mt-1 max-w-md text-[0.933rem] text-muted">{children}</p>}
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
