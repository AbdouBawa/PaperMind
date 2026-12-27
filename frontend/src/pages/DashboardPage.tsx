/** Dashboard: drei Kennzahlen, die Aufgaben nach Fälligkeit und die letzten Uploads. */

import { ArrowRight } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import type { Stats, Upload } from "../api/types";
import { staggerProps, useIntroOnce } from "../components/motion";
import { EmptyState, ErrorState, LoadingState } from "../components/states";
import { StatusBadge } from "../components/StatusBadge";
import { TaskForm, TaskList } from "../components/tasks";
import { PageHeader, SectionTitle, buttonClass } from "../components/ui";
import { useStats, useTasks, useUploads } from "../hooks/queries";
import { cn } from "../lib/cn";
import { formatDateTime } from "../lib/format";

export function DashboardPage() {
  const [now] = useState(() => new Date());
  const today = new Intl.DateTimeFormat("de-DE", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(now);
  return (
    <>
      <PageHeader
        title="Dashboard"
        description={<span className="num text-[0.933rem]">{today}</span>}
        actions={
          <Link to="/hochladen" className={buttonClass("primary")}>
            Hochladen
          </Link>
        }
      />
      <StatsRow />
      <div className="mt-10 grid gap-10 lg:grid-cols-[minmax(0,1fr)_21rem]">
        <TasksSection />
        <RecentUploads />
      </div>
    </>
  );
}

// ------------------------------------------------------------- Kennzahlen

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

function StatsRow() {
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

// --------------------------------------------------------------- Aufgaben

function TasksSection() {
  const [showDone, setShowDone] = useState(false);
  const tasks = useTasks(showDone ? {} : { status: "offen" });
  // Hier und nicht in der Liste, damit „Erledigte anzeigen“ nicht erneut einblendet
  const intro = useIntroOnce(Boolean(tasks.data && tasks.data.length > 0));

  return (
    <section aria-label="Aufgaben">
      <SectionTitle
        aside={
          <label className="flex cursor-pointer items-center gap-2 text-[0.867rem] text-muted">
            <input
              type="checkbox"
              checked={showDone}
              onChange={(event) => setShowDone(event.target.checked)}
              className="h-3.5 w-3.5 accent-(--pm-accent)"
            />
            Erledigte anzeigen
          </label>
        }
      >
        Aufgaben nach Fälligkeit
      </SectionTitle>

      {tasks.isPending ? (
        <LoadingState label="Aufgaben werden geladen" className="py-6" />
      ) : tasks.isError ? (
        <ErrorState
          title="Die Aufgaben konnten nicht geladen werden"
          error={tasks.error}
          onRetry={() => void tasks.refetch()}
        />
      ) : tasks.data.length === 0 ? (
        <EmptyState title={showDone ? "Noch keine Aufgaben" : "Keine offenen Aufgaben"}>
          Aufgaben legst du unten von Hand an. Fristen, die die KI erkennt, stehen auf der Prüfen-Seite, Aufgaben
          entstehen daraus noch nicht.
        </EmptyState>
      ) : (
        <TaskList tasks={tasks.data} intro={intro} />
      )}
      <TaskForm />
    </section>
  );
}

// ---------------------------------------------------------------- Uploads

function RecentUploads() {
  const uploads = useUploads(5);
  const intro = useIntroOnce(Boolean(uploads.data && uploads.data.length > 0));
  return (
    <section aria-label="Zuletzt hochgeladen">
      <SectionTitle
        aside={
          <Link
            to="/dokumente"
            className="inline-flex shrink-0 items-center gap-1 whitespace-nowrap text-[0.867rem] text-accent underline-offset-4 hover:underline"
          >
            Alle Dokumente
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        }
      >
        Zuletzt hochgeladen
      </SectionTitle>
      {uploads.isPending ? (
        <LoadingState label="Uploads werden geladen" className="py-6" />
      ) : uploads.isError ? (
        <ErrorState
          title="Die Uploads konnten nicht geladen werden"
          error={uploads.error}
          onRetry={() => void uploads.refetch()}
        />
      ) : uploads.data.length === 0 ? (
        <EmptyState title="Noch nichts hochgeladen">
          Über PaperMind hochgeladene Dateien erscheinen hier mit ihrem Importstatus.
        </EmptyState>
      ) : (
        <ul className="border-t border-line">
          {uploads.data.map((upload, index) => (
            <RecentUploadRow key={upload.id} upload={upload} intro={intro} index={index} />
          ))}
        </ul>
      )}
    </section>
  );
}

function RecentUploadRow({ upload, intro, index }: { upload: Upload; intro: boolean; index: number }) {
  const name = <span className="block truncate font-medium">{upload.filename}</span>;
  return (
    <li {...staggerProps(intro, index)} className={cn("border-b border-line py-3", intro && "stagger-in")}>
      {upload.paperless_doc_id ? (
        <Link to={`/dokumente/${upload.paperless_doc_id}`} className="hover:text-accent">
          {name}
        </Link>
      ) : (
        name
      )}
      <p className="mt-0.5 flex flex-wrap items-center justify-between gap-x-3 text-[0.867rem] text-muted">
        <span>{upload.chosen_type}</span>
        <StatusBadge status={upload.status} />
      </p>
      <p className="num mt-0.5 text-[0.8rem] text-faint">{formatDateTime(upload.created_at)}</p>
      {upload.status === "fehler" && upload.error_text && (
        <p className="mt-1 text-[0.8rem] text-danger">{upload.error_text}</p>
      )}
    </li>
  );
}
