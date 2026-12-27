/**
 * Chat über die eigenen Dokumente und Aufgaben: Ein lokales Sprachmodell antwortet mit Werkzeugen des Backends (F10),
 * mit Quellen und Aufgabenliste. Gesucht wird oben in der Kopfzeile.
 */

import { useSearchParams } from "react-router-dom";
import { PageHeader } from "@/components/ui/basics";
import { AskPanel } from "@/features/chat/components/AskPanel";
import { ScopeBar } from "@/features/chat/components/ScopeBar";
import { useConversation } from "@/features/chat/conversation";

export function ChatPage() {
  const [params, setParams] = useSearchParams();
  const wanted = Number(params.get("upload"));
  const uploadId = Number.isInteger(wanted) && wanted > 0 ? wanted : null;
  const conversation = useConversation(uploadId);
  function ask(question: string, scope?: number | null) {
    // Sonst stünde die Frage aus der Suche nach „Zurück“ noch einmal im Feld
    if (params.has("frage")) setParams(uploadId === null ? {} : { upload: String(uploadId) }, { replace: true });
    return conversation.ask(question, scope);
  }
  return (
    <>
      <PageHeader
        title="Chat"
        description="Fragen zu den eigenen Dokumenten und Aufgaben stellen. Alles läuft auf diesem Rechner."
      />
      {uploadId !== null && <ScopeBar uploadId={uploadId} onClear={() => setParams({})} />}
      <AskPanel {...conversation} ask={ask} suggestion={params.get("frage") ?? ""} />
    </>
  );
}
