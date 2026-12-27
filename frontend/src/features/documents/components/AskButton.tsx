import { MessageSquare } from "lucide-react";
import { Link } from "react-router-dom";
import { Button } from "@/components/ui/button";

/** Öffnet den Chat, beschränkt auf dieses Dokument. Befragen lässt sich nur, was PaperMind selbst gelesen hat. */
export function AskButton({ uploadId }: { uploadId: number | null }) {
  if (uploadId === null) {
    return (
      <p className="text-[0.867rem] text-muted">
        Im Chat nicht befragbar: PaperMind hat dieses Dokument nicht selbst gelesen.
      </p>
    );
  }
  return (
    <Button asChild variant="outline">
      <Link to={`/chat?upload=${uploadId}`}>
        <MessageSquare className="h-4 w-4" aria-hidden="true" />
        Im Chat befragen
      </Link>
    </Button>
  );
}
