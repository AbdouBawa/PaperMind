/**
 * Grundlayout „Karteikarte“: Reiter oben über einer hellen Karte auf dunklem Grund.
 * Auf schmalen Bildschirmen stehen die Reiter als Leiste am unteren Rand.
 * Reiter und Karte wechseln ihre Farbe je Seite (Zuordnung in NAV_ITEMS).
 */

import { FileText, HardDrive, LayoutDashboard, type LucideIcon, MessageSquare, ScanSearch, Upload } from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useHealth } from "../hooks/queries";
import { cn } from "../lib/cn";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
  /** Kartenfarbe (Klasse .tone-* in index.css) */
  tone: string;
  /** Reiterfarbe (Klassen vollständig ausgeschrieben, damit Tailwind sie findet) */
  tab: string;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, tone: "tone-himmel", tab: "bg-tab-himmel" },
  { to: "/hochladen", label: "Hochladen", icon: Upload, tone: "tone-mint", tab: "bg-tab-mint" },
  { to: "/dokumente", label: "Dokumente", icon: FileText, tone: "tone-sand", tab: "bg-tab-sand" },
  { to: "/pruefen", label: "Prüfen", icon: ScanSearch, tone: "tone-rose", tab: "bg-tab-rose" },
  { to: "/chat", label: "Chat", icon: MessageSquare, tone: "tone-flieder", tab: "bg-tab-flieder" },
];

/** Kartenfarbe der aktuellen Seite. Unterseiten gehören zu ihrem Reiter, unbekannte Seiten bekommen Mint. */
function toneFor(pathname: string): string {
  const match = NAV_ITEMS.find(({ to }) => (to === "/" ? pathname === "/" : pathname === to || pathname.startsWith(`${to}/`)));
  return match?.tone ?? "tone-mint";
}

/** Reserviert die Breite der fetten Schrift, damit der Reiterwechsel die Nachbarn nicht verschiebt. */
const TAB_LABEL =
  "flex flex-col items-center after:invisible after:block after:h-0 after:overflow-hidden after:font-bold after:content-[attr(data-label)]";

export const LOCAL_NOTE = "Lokaler Speicher · keine Cloud";

function Wordmark() {
  return <span className="font-serif text-[1.625rem] font-medium leading-none text-onbg">PaperMind</span>;
}

/** Zeigt, ob das Backend Paperless erreicht. Steht auf dem dunklen Grund, daher helle Farben. */
function ConnectionStatus() {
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
      className="flex items-center gap-2 whitespace-nowrap text-[0.8125rem] text-onbg-muted"
      role="status"
      title={health.data?.paperless.detail ?? undefined}
    >
      <span className={cn("h-2 w-2 shrink-0 rounded-full", dot)} aria-hidden="true" />
      {text}
    </p>
  );
}

function TopTabs() {
  return (
    <nav aria-label="Hauptnavigation" className="hidden items-end gap-[3px] pl-3 md:flex">
      {NAV_ITEMS.map(({ to, label, tab }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
         
          className={({ isActive }) =>
            cn(
              "flex items-center rounded-t-[10px] px-[22px] text-[0.9375rem] text-tab-ink transition-[height,filter] duration-300 ease-(--pm-spring)",
              tab,
              isActive ? "h-[52px] font-bold" : "h-11 font-medium hover:brightness-105",
            )
          }
        >
          <span data-label={label} className={TAB_LABEL}>
            {label}
          </span>
        </NavLink>
      ))}
    </nav>
  );
}

function BottomBar() {
  return (
    <nav
      aria-label="Hauptnavigation"
      className="on-ground fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 items-end gap-[3px] bg-bg px-1.5 pt-2 pb-[max(0.5rem,env(safe-area-inset-bottom))] shadow-[0_-6px_16px_rgb(0_0_0/0.3)] md:hidden"
    >
      {NAV_ITEMS.map(({ to, label, icon: Icon, tab }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
         
          className={({ isActive }) =>
            cn(
              "flex min-w-0 flex-col items-center justify-center gap-0.5 rounded-t-[10px] px-0.5 text-[0.75rem] text-tab-ink transition-[height] duration-300 ease-(--pm-spring)",
              tab,
              isActive ? "h-[58px] font-bold" : "h-12 font-medium",
            )
          }
        >
          <Icon className="h-[1.15rem] w-[1.15rem]" strokeWidth={1.75} aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}

export function Layout() {
  const { pathname } = useLocation();
  return (
    <div className="on-ground min-h-screen px-3 pb-28 pt-5 sm:px-6 md:px-10 md:pb-14 md:pt-7">
      <a
        href="#inhalt"
        className="fixed left-3 top-3 z-50 -translate-y-20 rounded-lg bg-onbg px-3 py-2 font-semibold text-bg focus:translate-y-0"
      >
        Zum Inhalt springen
      </a>
      <div className="mx-auto w-full max-w-[66rem]">
        <header className="mb-4 flex flex-wrap items-baseline justify-between gap-x-5 gap-y-1 px-1">
          <Wordmark />
          <ConnectionStatus />
        </header>
        <TopTabs />
        <main
          id="inhalt"
          tabIndex={-1}
          className={cn(
            "card-sheet min-h-[26rem] px-5 py-7 text-ink outline-none [--pm-focus:#14231a] sm:px-8 md:px-[50px] md:py-[50px]",
            toneFor(pathname),
          )}
        >
          <Outlet />
        </main>
        <p className="mt-6 flex items-center justify-center gap-2 text-[0.8125rem] text-onbg-muted">
          <HardDrive className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} aria-hidden="true" />
          {LOCAL_NOTE}
        </p>
      </div>
      <BottomBar />
    </div>
  );
}
