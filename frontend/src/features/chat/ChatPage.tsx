/**
 * Chat und Suche über die eigenen Dokumente (Meilenstein 2).
 * „Fragen“: Das Backend sucht passende Abschnitte und ein lokales Sprachmodell antwortet daraus, mit Quellen.
 * „Suchen“: zeigt die gefundenen Abschnitte selbst. Durchsuchbar sind nur Dokumente, die nach dem Upload gelesen wurden.
 */

import { PageHeader } from "@/components/ui/basics";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { AskPanel } from "@/features/chat/components/AskPanel";
import { SearchPanel } from "@/features/chat/components/SearchPanel";

export function ChatPage() {
  return (
    <>
      <PageHeader
        title="Chat"
        description="Fragen an die eigenen Dokumente stellen oder darin suchen. Alles läuft auf diesem Rechner."
      />
      <Tabs defaultValue="fragen">
        <TabsList aria-label="Art der Anfrage">
          <TabsTrigger value="fragen">Fragen</TabsTrigger>
          <TabsTrigger value="suchen">Suchen</TabsTrigger>
        </TabsList>
        <TabsContent value="fragen">
          <AskPanel />
        </TabsContent>
        <TabsContent value="suchen">
          <SearchPanel />
        </TabsContent>
      </Tabs>
    </>
  );
}
