/** Kopfzeile auf dem dunklen Grund: Name, Zustand von Paperless, Hochladen und Einstellungen. */

import { Settings, Upload } from "lucide-react";
import { NavLink } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import { useHealth } from "./health";

/** Zeigt, ob das Backend Paperless erreicht. */
function ConnectionStatus({ className }: { className?: string }) {
  const health = useHealth();
  let dot = "bg-onbg-muted";
  let text = "Verbindung wird geprüft";
  if (health.isError) {
    dot = "bg-onbg-err";
    text = "Backend nicht erreichbar";
  } else if (health.data) {
    const reachable = health.data.paperless.reachable;
    dot = reachable ? "bg-onbg-ok" : "bg-onbg-err";
    text = reachable ? "Paperless verbunden" : "Paperless nicht erreichbar";
  }
  return (
    <p
      className={cn("flex items-center gap-2 whitespace-nowrap text-[0.8125rem] text-onbg-muted", className)}
      role="status"
      title={health.data?.paperless.detail ?? undefined}
    >
      <span className={cn("h-2 w-2 shrink-0 rounded-full", dot)} aria-hidden="true" />
      {text}
    </p>
  );
}

export function Header() {
  return (
    <header className="mb-4 flex flex-wrap items-center gap-x-5 gap-y-1.5 px-1">
      <span className="font-serif text-[1.625rem] font-medium leading-none text-onbg">PaperMind</span>
      <div className="ml-auto flex items-center gap-1.5 md:order-last md:ml-0">
        <Button asChild size="sm" className="bg-onbg text-bg hover:bg-onbg hover:brightness-110">
          <NavLink to="/hochladen">
            <Upload className="h-4 w-4" aria-hidden="true" />
            Hochladen
          </NavLink>
        </Button>
        <Button
          asChild
          variant="ghost"
          size="icon"
          className="text-onbg hover:bg-onbg/15 hover:text-onbg aria-[current=page]:bg-onbg/15"
        >
          <NavLink to="/einstellungen" aria-label="Einstellungen" title="Einstellungen">
            <Settings className="h-5 w-5" strokeWidth={1.75} aria-hidden="true" />
          </NavLink>
        </Button>
      </div>
      {/* Am Handy eigene Zeile, sonst wird es neben den Knöpfen zu eng */}
      <ConnectionStatus className="basis-full md:ml-auto md:basis-auto" />
    </header>
  );
}
