import { Link } from "react-router-dom";
import { EmptyState } from "@/components/ui/states";
import { PageHeader, buttonClass } from "@/components/ui/basics";

export function NotFoundPage() {
  return (
    <>
      <PageHeader title="Seite nicht gefunden" />
      <EmptyState
        title="Unter dieser Adresse gibt es nichts."
        action={
          <Link to="/" className={buttonClass("secondary")}>
            Zum Dashboard
          </Link>
        }
      />
    </>
  );
}
