/** Verlauf des Gesprächs. Er bleibt beim Wechsel der Seite (ConversationProvider), beim Neuladen ist er weg. */

import { createContext, type Dispatch, type RefObject, type SetStateAction, use } from "react";
import { ApiError, errorMessage } from "@/lib/apiClient";
import { streamAnswer } from "./api";
import type { ChatEvent, ChatMessage, ChatSource, ChatTask, ChatTaskList } from "./types";

export interface Answer {
  id: number;
  question: string;
  /** Dokument, auf das die Frage beschränkt war */
  uploadId: number | null;
  text: string;
  /** Was der Chat gerade tut, solange noch kein Text da ist */
  step: string | null;
  sources: ChatSource[];
  cited: number[];
  taskLists: ChatTaskList[];
  proposals: ChatTask[];
  /** Entschiedene Vorschläge (Aufgaben-ID). Hier, damit sie entschieden bleiben, solange das Gespräch steht */
  decided: Record<number, "confirmed" | "rejected">;
  state: "running" | "done" | "failed";
  error: string | null;
}

const newAnswer = (id: number, question: string, uploadId: number | null): Answer => ({
  id,
  question,
  uploadId,
  text: "",
  step: null,
  sources: [],
  cited: [],
  taskLists: [],
  proposals: [],
  decided: {},
  state: "running",
  error: null,
});

export function applyEvent(answer: Answer, event: ChatEvent): Answer {
  switch (event.type) {
    case "step":
      // Text vor einem Werkzeug war noch keine Antwort
      return { ...answer, step: event.label, text: "" };
    case "text":
      return { ...answer, text: answer.text + event.text };
    case "sources":
      return { ...answer, sources: event.sources };
    case "tasks": {
      const others = answer.taskLists.filter((list) => list.title !== event.title);
      return { ...answer, taskLists: [...others, { title: event.title, tasks: event.tasks, overdue: event.overdue }] };
    }
    case "proposal":
      return { ...answer, proposals: [...answer.proposals, event.task] };
    case "done":
      return { ...answer, state: "done", cited: event.cited };
    case "error":
      return { ...answer, state: "failed", error: event.detail };
  }
}

/** Die letzten drei Fragen mit Antwort, älteste zuerst. Nur aus demselben Gespräch über dasselbe Dokument. */
export function historyOf(answers: Answer[], uploadId: number | null): ChatMessage[] {
  return answers
    .filter((answer) => answer.uploadId === uploadId && answer.state === "done")
    .slice(-3)
    .flatMap((answer) => [
      { role: "user" as const, text: answer.question },
      { role: "assistant" as const, text: answer.text },
    ]);
}

export const ConversationStore = createContext<{
  answers: Answer[];
  setAnswers: Dispatch<SetStateAction<Answer[]>>;
  running: RefObject<AbortController | null>;
} | null>(null);

export function useConversation(uploadId: number | null) {
  const store = use(ConversationStore);
  if (!store) throw new Error("useConversation braucht einen ConversationProvider.");
  const { answers, setAnswers, running } = store;

  function decide(answerId: number, taskId: number, decision: "confirmed" | "rejected") {
    setAnswers((all) =>
      all.map((answer) =>
        answer.id === answerId ? { ...answer, decided: { ...answer.decided, [taskId]: decision } } : answer,
      ),
    );
  }

  /** ``scope``: Ein neuer Versuch fragt dasselbe Dokument wie beim ersten Mal. */
  async function ask(question: string, scope = uploadId) {
    const controller = new AbortController();
    running.current = controller;
    const id = Date.now();
    const update = (change: (answer: Answer) => Answer) => {
      if (controller.signal.aborted) return;
      setAnswers((all) => all.map((answer) => (answer.id === id ? change(answer) : answer)));
    };
    const history = historyOf(answers, scope);
    setAnswers((all) => [...all, newAnswer(id, question, scope)]);
    try {
      let finished = false;
      for await (const event of streamAnswer({ question, history, upload_id: scope }, controller.signal)) {
        finished = event.type === "done" || event.type === "error";
        update((answer) => applyEvent(answer, event));
      }
      if (!finished) throw new ApiError("Die Antwort ist mittendrin abgebrochen.", 0, "interrupted");
    } catch (error) {
      update((answer) => ({ ...answer, state: "failed", error: errorMessage(error) }));
    }
  }

  return { answers, ask, decide, busy: answers.some((answer) => answer.state === "running") };
}

export type Conversation = ReturnType<typeof useConversation>;
