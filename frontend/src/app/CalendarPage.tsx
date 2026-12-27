import { Link } from "react-router-dom";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { EmptyState } from "@/components/ui/states";

/** Platzhalter, bis der Kalender gebaut ist (docs/features/W02-kalender.md). */
export function CalendarPage() {
  return (
    <>
      <PageHeader title="Kalender" />
      <EmptyState
        title="Der Kalender ist noch nicht gebaut"
        action={
          <Button asChild variant="outline">
            <Link to="/">Zur Übersicht</Link>
          </Button>
        }
      >
        Bis dahin stehen Aufgaben nach Fälligkeit in der Übersicht und erkannte Fristen unter „Prüfen“.
      </EmptyState>
    </>
  );
}
