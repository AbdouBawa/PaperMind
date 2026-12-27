import { SectionTitle } from "@/components/ui/basics";
import { ErrorState, LoadingState } from "@/components/ui/states";
import { useStats } from "@/features/dashboard/queries";
import type { Stats } from "@/features/dashboard/types";
import { cn } from "@/lib/cn";

interface FigureProps {
  label: string;
  value: number;
  hint: string;
  /** Farbe der Zahl, nur wenn der Wert größer als null ist */
  tone?: string;
}

function Figure({ label, value, hint, tone }: FigureProps) {
  return (
    <div className="border-t border-line-strong py-4 sm:border-l sm:border-t-0 sm:py-1 sm:pl-6 sm:first:border-l-0 sm:first:pl-0">
      <dt className="label">{label}</dt>
      <dd className={cn("num mt-1 text-[2.4rem] font-medium leading-none", value > 0 && tone)}>{value}</dd>
      <p className="mt-2 text-[0.867rem] text-muted">{hint}</p>
    </div>
  );
}

export function StatsRow() {
  const stats = useStats();
  if (stats.isPending) return <LoadingState label="Kennzahlen werden geladen" className="py-6" />;
  if (stats.isError) {
    return (
      <ErrorState
        title="Die Kennzahlen konnten nicht geladen werden"
        error={stats.error}
        onRetry={() => void stats.refetch()}
      />
    );
  }
  const data: Stats = stats.data;
  return (
    <section aria-label="Kennzahlen">
      <SectionTitle>Kennzahlen</SectionTitle>
      <dl className="grid sm:grid-cols-3">
        <Figure
          label="Überfällig"
          value={data.tasks_overdue}
          hint="offene Aufgaben mit abgelaufener Frist"
          tone="text-danger"
        />
        <Figure
          label="Diese Woche fällig"
          value={data.tasks_due_this_week}
          hint="heute und in den nächsten sechs Tagen"
          tone="text-warn"
        />
        <Figure label="Erledigt" value={data.tasks_done} hint="abgehakte Aufgaben insgesamt" />
      </dl>
      <p className="mt-5 border-t border-line pt-3 text-[0.867rem] text-muted">
        <span className="num text-ink">{data.documents_total ?? "–"}</span>{" "}
        {data.documents_total === null
          ? "Dokumente (Paperless nicht erreichbar)"
          : data.documents_total === 1
            ? "Dokument im Archiv"
            : "Dokumente im Archiv"}
        {" · "}
        <span className="num text-ink">{data.uploads_last_7_days}</span>{" "}
        {data.uploads_last_7_days === 1 ? "Upload" : "Uploads"} in den letzten 7 Tagen
        {" · "}
        <span className="num text-ink">{data.tasks_open}</span>{" "}
        {data.tasks_open === 1 ? "offene Aufgabe" : "offene Aufgaben"}
      </p>
    </section>
  );
}
