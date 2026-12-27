/**
 * Entscheidungen auf der Seite „Prüfen“. Sie liegen über den Seiten, damit der Reiter dieselbe Zahl zeigt
 * und beim Wechseln nichts verloren geht. Gespeichert werden sie noch nicht (docs/features/F06-angaben-speichern.md).
 */

import {
  type Dispatch,
  type ReactNode,
  type SetStateAction,
  createContext,
  useContext,
  useMemo,
  useState,
} from "react";
import type { Decisions } from "./review";

interface DecisionsState {
  decisions: Decisions;
  setDecisions: Dispatch<SetStateAction<Decisions>>;
}

const DecisionsContext = createContext<DecisionsState | null>(null);

export function ReviewDecisionsProvider({ children }: { children: ReactNode }) {
  const [decisions, setDecisions] = useState<Decisions>({});
  const state = useMemo(() => ({ decisions, setDecisions }), [decisions]);
  return <DecisionsContext value={state}>{children}</DecisionsContext>;
}

export function useReviewDecisions(): DecisionsState {
  const state = useContext(DecisionsContext);
  if (!state) throw new Error("useReviewDecisions braucht den ReviewDecisionsProvider.");
  return state;
}
