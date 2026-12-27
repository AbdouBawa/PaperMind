/** Übersicht: Was muss ich tun? Aufgaben nach Fälligkeit, darunter neue Dokumente und die Kennzahlen. */

import { type ReactNode, useState } from "react";
import { PageHeader } from "@/components/ui/basics";
import { RecentUploads } from "@/features/dashboard/components/RecentUploads";
import { StatsRow } from "@/features/dashboard/components/StatsRow";
import { TasksSection } from "@/features/dashboard/components/TasksSection";

/** ``persons``: Abschnitt eines anderen Themas, den der Rahmen (`App.tsx`) hineingibt. */
export function DashboardPage({ persons }: { persons: ReactNode }) {
  const [now] = useState(() => new Date());
  const today = new Intl.DateTimeFormat("de-DE", {
    weekday: "long",
    day: "numeric",
    month: "long",
    year: "numeric",
  }).format(now);
  return (
    <>
      <PageHeader title="Übersicht" description={<span className="num text-[0.933rem]">{today}</span>} />
      <TasksSection />
      <div className="mt-12">
        <RecentUploads />
      </div>
      {persons}
      <div className="mt-12">
        <StatsRow />
      </div>
    </>
  );
}
