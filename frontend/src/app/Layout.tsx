/**
 * Grundlayout „Karteikarte“: Reiter oben über einer hellen Karte auf dunklem Grund.
 * Auf schmalen Bildschirmen stehen die Reiter als Leiste am unteren Rand.
 * Reiter und Karte wechseln ihre Farbe je Seite (Zuordnung in NAV_ITEMS).
 */

import {
  CalendarDays,
  FileText,
  HardDrive,
  LayoutDashboard,
  type LucideIcon,
  MessageSquare,
  ScanSearch,
} from "lucide-react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { usePendingReviews } from "@/features/review/usePendingReviews";
import { cn } from "@/lib/cn";
import { Header } from "./Header";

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
  { to: "/", label: "Übersicht", icon: LayoutDashboard, tone: "tone-himmel", tab: "bg-tab-himmel" },
  { to: "/dokumente", label: "Dokumente", icon: FileText, tone: "tone-sand", tab: "bg-tab-sand" },
  { to: "/pruefen", label: "Prüfen", icon: ScanSearch, tone: "tone-rose", tab: "bg-tab-rose" },
  { to: "/kalender", label: "Kalender", icon: CalendarDays, tone: "tone-mint", tab: "bg-tab-mint" },
  { to: "/chat", label: "Chat", icon: MessageSquare, tone: "tone-flieder", tab: "bg-tab-flieder" },
];

/** Kartenfarbe der aktuellen Seite. Unterseiten gehören zu ihrem Reiter, Seiten ohne Reiter bekommen Mint. */
function toneFor(pathname: string): string {
  const match = NAV_ITEMS.find(({ to }) =>
    to === "/" ? pathname === "/" : pathname === to || pathname.startsWith(`${to}/`),
  );
  return match?.tone ?? "tone-mint";
}

/** Reserviert die Breite der fetten Schrift, damit der Reiterwechsel die Nachbarn nicht verschiebt. */
const TAB_LABEL =
  "flex flex-col items-center after:invisible after:block after:h-0 after:overflow-hidden after:font-bold after:content-[attr(data-label)]";

export const LOCAL_NOTE = "Lokaler Speicher · keine Cloud";

/** Zahl offener Einträge neben einem Reiter. Bei null steht dort nichts. */
function Count({ value, className }: { value: number; className?: string }) {
  if (value === 0) return null;
  return (
    <span
      className={cn(
        "num inline-flex h-5 min-w-5 items-center justify-center rounded-full bg-tab-ink px-1.5 text-[0.75rem] font-semibold text-tab-rose",
        className,
      )}
    >
      {value}
      <span className="sr-only"> offen</span>
    </span>
  );
}

function TopTabs({ pending }: { pending: number }) {
  return (
    <nav aria-label="Hauptnavigation" className="hidden min-h-[52px] items-end gap-[3px] pl-3 md:flex">
      {NAV_ITEMS.map(({ to, label, tab }) => (
        <NavLink
          key={to}
          to={to}
          end={to === "/"}

          className={({ isActive }) =>
            cn(
              "flex items-center gap-2 rounded-t-[10px] px-[22px] text-[0.9375rem] text-tab-ink transition-[height,filter] duration-300 ease-(--pm-spring)",
              tab,
              isActive ? "h-[52px] font-bold" : "h-11 font-medium hover:brightness-105",
            )
          }
        >
          <span data-label={label} className={TAB_LABEL}>
            {label}
          </span>
          {to === "/pruefen" && <Count value={pending} />}
        </NavLink>
      ))}
    </nav>
  );
}

function BottomBar({ pending }: { pending: number }) {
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
              "relative flex min-w-0 flex-col items-center justify-center gap-0.5 rounded-t-[10px] px-0.5 text-[0.75rem] text-tab-ink transition-[height] duration-300 ease-(--pm-spring)",
              tab,
              isActive ? "h-[58px] font-bold" : "h-12 font-medium",
            )
          }
        >
          <Icon className="h-[1.15rem] w-[1.15rem]" strokeWidth={1.75} aria-hidden="true" />
          {label}
          {to === "/pruefen" && (
            <Count value={pending} className="absolute right-1 top-1 h-[1.125rem] min-w-[1.125rem] px-1" />
          )}
        </NavLink>
      ))}
    </nav>
  );
}

export function Layout() {
  const { pathname } = useLocation();
  const pending = usePendingReviews();
  return (
    <div className="on-ground min-h-screen px-3 pb-28 pt-5 sm:px-6 md:px-10 md:pb-14 md:pt-7">
      <a
        href="#inhalt"
        className="fixed left-3 top-3 z-50 -translate-y-20 rounded-lg bg-onbg px-3 py-2 font-semibold text-bg focus:translate-y-0"
      >
        Zum Inhalt springen
      </a>
      <div className="mx-auto w-full max-w-[66rem]">
        <Header />
        <TopTabs pending={pending} />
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
      <BottomBar pending={pending} />
    </div>
  );
}
