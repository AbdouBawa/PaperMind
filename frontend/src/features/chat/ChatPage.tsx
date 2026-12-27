/**
 * Chat und Suche über die eigenen Dokumente (Meilenstein 2).
 * „Fragen“: Das Backend sucht passende Abschnitte und ein lokales Sprachmodell antwortet daraus, mit Quellen.
 * „Suchen“: zeigt die gefundenen Abschnitte selbst. Durchsuchbar sind nur Dokumente, die nach dem Upload gelesen wurden.
 */

import { useState } from "react";
import { PageHeader } from "@/components/ui/basics";
import { AskPanel } from "@/features/chat/components/AskPanel";
import { ModelPicker } from "@/features/chat/components/ModelPicker";
import { SearchPanel } from "@/features/chat/components/SearchPanel";
import { cn } from "@/lib/cn";

type Mode = "fragen" | "suchen";

export function ChatPage() {
  const [mode, setMode] = useState<Mode>("fragen");
  return (
    <>
      <PageHeader
        title="Chat"
        description="Fragen an die eigenen Dokumente stellen oder darin suchen. Alles läuft auf diesem Rechner."
      />
      <div
        role="group"
        aria-label="Art der Anfrage"
        className="mb-6 inline-flex rounded-lg border border-line-strong p-1"
      >
        {(["fragen", "suchen"] as const).map((value) => (
          <button
            key={value}
            type="button"
            aria-pressed={mode === value}
            onClick={() => setMode(value)}
            className={cn(
              "h-11 rounded-md px-4 text-[0.933rem] transition-colors duration-150 md:h-9",
              mode === value ? "bg-raised font-semibold text-ink" : "text-muted hover:text-ink",
            )}
          >
            {value === "fragen" ? "Fragen" : "Suchen"}
          </button>
        ))}
      </div>
      {mode === "fragen" ? (
        <>
          <ModelPicker />
          <AskPanel />
        </>
      ) : (
        <SearchPanel />
      )}
    </>
  );
}
