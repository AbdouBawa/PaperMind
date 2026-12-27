/** Dashboard: drei Kennzahlen, die Aufgaben nach Fälligkeit und die letzten Uploads. */

import { useState } from "react";
import { Link } from "react-router-dom";
import { PageHeader, buttonClass } from "@/components/ui/basics";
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
