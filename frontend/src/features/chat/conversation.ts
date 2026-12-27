/** Verlauf des Gesprächs. Er steht nur im Speicher der Seite, beim Neuladen ist er weg. */

import { useEffect, useRef, useState } from "react";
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

export function useConversation(uploadId: number | null) {
  const [answers, setAnswers] = useState<Answer[]>([]);
  const running = useRef<AbortController | null>(null);
  useEffect(() => () => running.current?.abort(), []);

  async function ask(question: string) {
    const controller = new AbortController();
    running.current = controller;
    const id = Date.now();
    const update = (change: (answer: Answer) => Answer) => {
      if (controller.signal.aborted) return;
      setAnswers((all) => all.map((answer) => (answer.id === id ? change(answer) : answer)));
    };
    const history = historyOf(answers, uploadId);
    setAnswers((all) => [...all, newAnswer(id, question, uploadId)]);
    try {
      let finished = false;
      for await (const event of streamAnswer({ question, history, upload_id: uploadId }, controller.signal)) {
        finished = event.type === "done" || event.type === "error";
        update((answer) => applyEvent(answer, event));
      }
      if (!finished) throw new ApiError("Die Antwort ist mittendrin abgebrochen.", 0, "interrupted");
    } catch (error) {
      update((answer) => ({ ...answer, state: "failed", error: errorMessage(error) }));
    }
  }

  return { answers, ask, busy: answers.some((answer) => answer.state === "running") };
}

export type Conversation = ReturnType<typeof useConversation>;
