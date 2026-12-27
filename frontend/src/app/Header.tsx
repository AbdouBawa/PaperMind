/** Kopfzeile auf dem dunklen Grund: Name, Suche, Zustand von Paperless und KI, Hochladen und Einstellungen. */

import { Search, Settings, Upload } from "lucide-react";
import type { ReactNode, SyntheticEvent } from "react";
import { Link, NavLink, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/cn";
import { useHealth } from "./health";

function Status({ tone, title, children }: { tone: "ok" | "err" | "idle"; title?: string; children: ReactNode }) {
  const dot = { ok: "bg-onbg-ok", err: "bg-onbg-err", idle: "bg-onbg-muted" }[tone];
  return (
    <span className="flex items-center gap-2" title={title}>
      <span className={cn("h-2 w-2 shrink-0 rounded-full", dot)} aria-hidden="true" />
      {children}
    </span>
  );
}

/** Zeigt, ob das Backend Paperless und die KI (LM Studio) erreicht. */
function ConnectionStatus({ className }: { className?: string }) {
  const { data, isError } = useHealth();
  return (
    <div
      className={cn("flex items-center gap-x-4 whitespace-nowrap text-[0.8125rem] text-onbg-muted", className)}
      role="status"
    >
      {isError ? (
        <Status tone="err">Backend nicht erreichbar</Status>
      ) : !data ? (
        <Status tone="idle">Verbindung wird geprüft</Status>
      ) : (
        <>
          <Status tone={data.paperless.reachable ? "ok" : "err"} title={data.paperless.detail ?? undefined}>
            {data.paperless.reachable ? "Paperless verbunden" : "Paperless nicht erreichbar"}
          </Status>
          <Status tone={data.ai.reachable ? "ok" : "err"}>
            {data.ai.reachable ? (
              "KI läuft"
            ) : (
              <Link to="/einstellungen#sprachmodell" className="text-onbg underline underline-offset-4">
                KI ist aus
              </Link>
            )}
          </Status>
        </>
      )}
    </div>
  );
}

/** Eine Suche für alles, von jeder Seite aus. */
function SearchBox({ className }: { className?: string }) {
  const [params] = useSearchParams();
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const shown = pathname === "/suche" ? (params.get("q") ?? "") : "";
  function submit(event: SyntheticEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = new FormData(event.currentTarget).get("q");
    if (typeof text === "string" && text.trim()) {
      void navigate(`/suche?${new URLSearchParams({ q: text.trim() }).toString()}`);
    }
  }
  return (
    <form role="search" aria-label="Alles durchsuchen" onSubmit={submit} className={cn("relative", className)}>
      <Search
        className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-onbg-muted"
        aria-hidden="true"
      />
      {/* key: Nach „Zurück“ oder auf einer anderen Seite steht wieder das Passende im Feld */}
      <input
        key={shown}
        type="search"
        name="q"
        aria-label="Alles durchsuchen"
        placeholder="Dokumente durchsuchen"
        defaultValue={shown}
        maxLength={500}
        enterKeyHint="search"
        className="h-11 w-full rounded-lg bg-onbg/10 pl-9 pr-3 text-onbg placeholder:text-onbg-muted md:h-9"
      />
    </form>
  );
}

export function Header() {
  return (
    <header className="mb-4 flex flex-wrap items-center gap-x-5 gap-y-2.5 px-1">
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
      {/* Am Handy eigene Zeilen, sonst wird es neben den Knöpfen zu eng */}
      <SearchBox className="basis-full md:max-w-xs md:flex-1 md:basis-auto" />
      <ConnectionStatus className="basis-full md:ml-auto md:basis-auto" />
    </header>
  );
}
