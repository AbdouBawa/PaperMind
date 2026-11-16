/**
 * Grundlayout: Seitenleiste links, Inhalt rechts.
 * Auf schmalen Bildschirmen wird die Seitenleiste zur Leiste am unteren Rand.
 */

import { FileText, HardDrive, LayoutDashboard, type LucideIcon, MessageSquare, ScanSearch, Upload } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useHealth } from "../hooks/queries";
import { cn } from "../lib/cn";

interface NavItem {
  to: string;
  label: string;
  icon: LucideIcon;
}

const NAV_ITEMS: NavItem[] = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/hochladen", label: "Hochladen", icon: Upload },
  { to: "/dokumente", label: "Dokumente", icon: FileText },
  { to: "/pruefen", label: "Prüfen", icon: ScanSearch },
  { to: "/chat", label: "Chat", icon: MessageSquare },
];

export const LOCAL_NOTE = "Lokaler Speicher · keine Cloud";

function Wordmark() {
  return (
    <div className="flex items-baseline gap-2 px-3">
      <span className="text-[1.2rem] font-semibold tracking-[-0.02em]">PaperMind</span>
      <span className="label">M1</span>
    </div>
  );
}

/** Zeigt, ob das Backend Paperless erreicht. */
function ConnectionStatus() {
  const health = useHealth();
  let dot = "bg-line-strong";
  let text = "Verbindung wird geprüft";
  if (health.isError) {
    dot = "bg-danger";
    text = "Backend nicht erreichbar";
  } else if (health.data) {
    const reachable = health.data.paperless.reachable;
    dot = reachable ? "bg-ok" : "bg-danger";
    text = reachable ? "Paperless verbunden" : "Paperless nicht erreichbar";
  }
  return (
    <p className="flex items-center gap-2 whitespace-nowrap text-[0.8rem] text-muted" role="status" title={health.data?.paperless.detail ?? undefined}>
      <span className={cn("h-2 w-2 shrink-0 rounded-full", dot)} aria-hidden="true" />
      {text}
    </p>
  );
}

function Sidebar() {
  return (
    <aside className="fixed inset-y-0 left-0 hidden w-60 flex-col border-r border-line bg-surface px-3 py-6 md:flex">
      <Wordmark />
      <nav aria-label="Hauptnavigation" className="mt-8 flex flex-col gap-0.5">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }) =>
              cn(
                "relative flex h-10 items-center gap-3 rounded-sm px-3 text-[0.933rem] transition-colors duration-150",
                isActive ? "bg-raised font-medium text-ink" : "text-muted hover:bg-raised hover:text-ink",
              )
            }
          >
            {({ isActive }) => (
              <>
                {/* Schmale Marke in der Akzentfarbe statt einer vollflächigen Hervorhebung */}
                <span
                  className={cn("absolute inset-y-2 left-0 w-0.5 rounded-full", isActive ? "bg-accent" : "bg-transparent")}
                  aria-hidden="true"
                />
                <Icon className="h-4 w-4 shrink-0" strokeWidth={1.75} aria-hidden="true" />
                {label}
              </>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="mt-auto flex flex-col gap-2.5 border-t border-line px-3 pt-4">
        <ConnectionStatus />
        <p className="flex items-center gap-2 whitespace-nowrap text-[0.8rem] text-faint">
          <HardDrive className="h-3.5 w-3.5 shrink-0" strokeWidth={1.75} aria-hidden="true" />
          {LOCAL_NOTE}
        </p>
      </div>
    </aside>
  );
}

function BottomBar() {
  return (
    <nav
      aria-label="Hauptnavigation"
      className="fixed inset-x-0 bottom-0 z-30 grid grid-cols-5 border-t border-line bg-surface pb-[env(safe-area-inset-bottom)] md:hidden"
    >
      {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}
          className={({ isActive }) =>
            cn(
              "flex h-14 flex-col items-center justify-center gap-1 text-[0.733rem] transition-colors duration-150",
              isActive ? "font-medium text-accent" : "text-muted",
            )
          }
        >
          <Icon className="h-[1.2rem] w-[1.2rem]" strokeWidth={1.75} aria-hidden="true" />
          {label}
        </NavLink>
      ))}
    </nav>
  );
}

export function Layout() {
  return (
    <>
      <a
        href="#inhalt"
        className="fixed left-3 top-3 z-50 -translate-y-20 rounded-sm bg-accent px-3 py-2 font-medium text-on-accent focus:translate-y-0"
      >
        Zum Inhalt springen
      </a>
      <Sidebar />
      <header className="flex items-center justify-between border-b border-line bg-surface px-4 py-3 md:hidden">
        <Wordmark />
        <ConnectionStatus />
      </header>
      <main id="inhalt" tabIndex={-1} className="pb-24 outline-none md:ml-60 md:pb-0">
        <div className="mx-auto w-full max-w-[72rem] px-4 py-6 sm:px-8 md:px-10 md:py-10">
          <Outlet />
          <p className="mt-12 text-center text-[0.8rem] text-faint md:hidden">{LOCAL_NOTE}</p>
        </div>
      </main>
      <BottomBar />
    </>
  );
}
