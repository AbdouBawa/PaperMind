/**
 * Chat und Suche über die eigenen Dokumente und Aufgaben.
 * „Fragen“: Ein lokales Sprachmodell antwortet mit Werkzeugen des Backends (F10), mit Quellen und Aufgabenliste.
 * „Suchen“: zeigt die gefundenen Abschnitte selbst. Durchsuchbar sind nur Dokumente, die nach dem Upload gelesen wurden.
 */

import { useSearchParams } from "react-router-dom";
import { PageHeader } from "@/components/ui/basics";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AskPanel } from "@/features/chat/components/AskPanel";
import { ScopeBar } from "@/features/chat/components/ScopeBar";
import { SearchPanel } from "@/features/chat/components/SearchPanel";
import { useConversation } from "@/features/chat/conversation";

export function ChatPage() {
  const [params, setParams] = useSearchParams();
  const wanted = Number(params.get("upload"));
  const uploadId = Number.isInteger(wanted) && wanted > 0 ? wanted : null;
  // Hier und nicht im Reiter, damit das Gespräch beim Wechsel zu „Suchen“ bleibt
  const conversation = useConversation(uploadId);
  return (
    <>
      <PageHeader
        title="Chat"
        description="Fragen zu den eigenen Dokumenten und Aufgaben stellen oder suchen. Alles läuft auf diesem Rechner."
      />
      <Tabs defaultValue="fragen">
        <TabsList aria-label="Art der Anfrage">
          <TabsTrigger value="fragen">Fragen</TabsTrigger>
          <TabsTrigger value="suchen">Suchen</TabsTrigger>
        </TabsList>
        <TabsContent value="fragen">
          {uploadId !== null && <ScopeBar uploadId={uploadId} onClear={() => setParams({})} />}
          <AskPanel {...conversation} />
        </TabsContent>
        <TabsContent value="suchen">
          <SearchPanel />
        </TabsContent>
      </Tabs>
    </>
  );
}
