import { useState } from "react";
import { SectionTitle } from "@/components/ui/basics";
import { Button } from "@/components/ui/button";
import { ErrorState } from "@/components/ui/states";
import { useSplitStack, useStacks } from "@/features/splitting/queries";
import type { Stack } from "@/features/splitting/types";
import { PageImage } from "./PageImage";
import { StackEditor } from "./StackEditor";

/** Stapel, bei denen die KI nicht sicher ist. Steht unter „Prüfen“ ganz oben, vorher wird nichts davon abgelegt. */
export function WaitingStacks() {
  const stacks = useStacks();
  if (stacks.isError) {
    return (
      <ErrorState
        className="mb-8"
        title="Die wartenden Stapel konnten nicht geladen werden"
        error={stacks.error}
        onRetry={() => void stacks.refetch()}
      />
    );
  }
  return stacks.data?.map((stack) => <WaitingStack key={stack.upload_id} stack={stack} />);
}

/** Erst die einfache Frage. Nur wer „mehrere“ wählt, verteilt die Seiten. */
function WaitingStack({ stack }: { stack: Stack }) {
  const [several, setSeveral] = useState(false);
  return (
    <section aria-label={`Datei ${stack.filename}`} className="mb-14">
      <SectionTitle aside={<span className="num text-[0.867rem] text-muted">{stack.pages} Seiten</span>}>
        {several ? "Welche Seiten gehören zusammen?" : "Ist das ein Dokument oder sind es mehrere?"}
      </SectionTitle>
      <p className="num mb-5 break-words font-medium">{stack.filename}</p>
      {several ? (
        <>
          <p className="mb-5 max-w-2xl text-muted">
            Jeder Kasten wird ein eigenes Dokument. Die Einteilung ist ein Vorschlag der KI, du kannst sie unter jeder
            Seite ändern.
          </p>
          <StackEditor
            stack={stack}
            actions={
              <Button variant="ghost" onClick={() => setSeveral(false)}>
                Zurück
              </Button>
            }
          />
        </>
      ) : (
        <OneOrSeveral stack={stack} onSeveral={() => setSeveral(true)} />
      )}
    </section>
  );
}

function OneOrSeveral({ stack, onSeveral }: { stack: Stack; onSeveral: () => void }) {
  const keep = useSplitStack();
  return (
    <>
      <div className="flex flex-wrap gap-3">
        <Button disabled={keep.isPending} onClick={() => keep.mutate({ uploadId: stack.upload_id, starts: [] })}>
          {keep.isPending ? "Wird gespeichert …" : "Ein Dokument"}
        </Button>
        <Button variant="outline" disabled={keep.isPending} onClick={onSeveral}>
          Mehrere Dokumente
        </Button>
      </div>
      <p className="mt-3 max-w-2xl text-[0.933rem] text-muted">
        Ein Vertrag mit Anlagen ist ein Dokument. Mehrere sind es zum Beispiel, wenn du verschiedene Briefe auf einmal
        gescannt hast.
      </p>
      {keep.isError && <ErrorState className="mt-4" title="Nicht gespeichert" error={keep.error} />}
      <ul className="mt-6 grid grid-cols-3 gap-3 sm:grid-cols-6">
        {Array.from({ length: stack.pages }, (_, index) => (
          <li key={index}>
            <PageImage stack={stack} page={index + 1} />
          </li>
        ))}
      </ul>
    </>
  );
}
