import { Link } from "react-router-dom";
import { EmptyState } from "@/components/ui/states";
import { PageHeader } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";

export function NotFoundPage() {
  return (
    <>
      <PageHeader title="Seite nicht gefunden" />
      <EmptyState
        title="Unter dieser Adresse gibt es nichts."
        action={
          <Button asChild variant="outline">
            <Link to="/">Zur Übersicht</Link>
          </Button>
        }
      />
    </>
  );
}
