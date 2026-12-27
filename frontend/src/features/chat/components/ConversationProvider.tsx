import { type ReactNode, useEffect, useRef, useState } from "react";
import { type Answer, ConversationStore } from "@/features/chat/conversation";

/** Hält das Gespräch über alle Seiten: Wer zwischendurch sucht oder ein Dokument öffnet, findet es danach wieder. */
export function ConversationProvider({ children }: { children: ReactNode }) {
  const [answers, setAnswers] = useState<Answer[]>([]);
  const running = useRef<AbortController | null>(null);
  useEffect(() => () => running.current?.abort(), []);
  return <ConversationStore value={{ answers, setAnswers, running }}>{children}</ConversationStore>;
}
