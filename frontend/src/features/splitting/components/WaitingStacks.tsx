import { SectionTitle } from "@/components/ui/basics";
import { ErrorState } from "@/components/ui/states";
import { useStacks } from "@/features/splitting/queries";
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
  return stacks.data?.map((stack) => (
    <section key={stack.upload_id} aria-label={`Stapel ${stack.filename}`} className="mb-14">
      <SectionTitle aside={<span className="num text-[0.867rem] text-muted">{stack.pages} Seiten</span>}>
        Wo beginnt ein neues Dokument?
      </SectionTitle>
      <p className="mb-5 max-w-2xl text-muted">
        <span className="num font-medium text-ink">{stack.filename}</span> wartet, bis du die unsicheren Stellen
        entschieden hast. Ein Klick zwischen zwei Seiten trennt oder verbindet sie.
      </p>
      <StackEditor stack={stack} />
    </section>
  ));
}
