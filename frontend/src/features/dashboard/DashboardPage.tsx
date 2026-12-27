/** Übersicht: Was muss ich tun? Aufgaben nach Fälligkeit, darunter neue Dokumente und die Kennzahlen. */

import { useState } from "react";
import { PageHeader } from "@/components/ui/basics";
import { RecentUploads } from "@/features/dashboard/components/RecentUploads";
import { StatsRow } from "@/features/dashboard/components/StatsRow";
import { TasksSection } from "@/features/dashboard/components/TasksSection";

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
      <PageHeader title="Übersicht" description={<span className="num text-[0.933rem]">{today}</span>} />
      <TasksSection />
      <div className="mt-12">
        <RecentUploads />
      </div>
      <div className="mt-12">
        <StatsRow />
      </div>
    </>
  );
}
