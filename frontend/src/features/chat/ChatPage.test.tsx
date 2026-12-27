import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Link, MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, expect, it, vi } from "vitest";
import { completeTask, getChatDocument, streamAnswer } from "./api";
import { ChatPage } from "./ChatPage";
import { ConversationProvider } from "./components/ConversationProvider";
import type { ChatDocument, ChatEvent, ChatTask } from "./types";

vi.mock("./api");

const letter: ChatDocument = {
  upload_id: 5,
  title: "Mietbrief",
  filename: "miete.pdf",
  paperless_doc_id: 12,
  place: null,
};
const task: ChatTask = { id: 7, description: "Miete zahlen", due_date: null, needs_review: false, document: letter };
const done: ChatEvent = { type: "done", model: "gemma", cited: [1] };

function answerWith(...events: ChatEvent[]) {
  vi.mocked(streamAnswer).mockImplementationOnce(async function* () {
    await Promise.resolve();
    yield* events;
  });
}

function open(path = "/chat") {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const invalidate = vi.spyOn(client, "invalidateQueries");
  render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <ConversationProvider>
          <Routes>
            <Route path="/chat" element={<ChatPage />} />
            <Route path="/suche" element={<Link to="/chat">zum Chat</Link>} />
          </Routes>
          <Link to="/suche">zur Suche</Link>
        </ConversationProvider>
      </MemoryRouter>
    </QueryClientProvider>,
  );
  const user = userEvent.setup();
  const ask = async (question: string) => {
    await user.type(screen.getByRole("textbox"), question);
    await user.click(screen.getByRole("button", { name: "Fragen" }));
  };
  return { user, ask, invalidate };
}

beforeEach(() => {
  vi.clearAllMocks();
});

it("zeigt Antwort, Quelle mit Seite und schickt bei der Rückfrage den Verlauf mit", async () => {
  const source = { n: 1, document: letter, text: "Die Miete beträgt 780 Euro.", headings: [], pages: [2] };
  answerWith(
    { type: "text", text: "Ich sehe nach" },
    { type: "step", label: "Sucht in den Dokumenten" },
    { type: "sources", sources: [source] },
    { type: "text", text: "780 " },
    { type: "text", text: "Euro [1]." },
    done,
  );
  const { ask } = open();
  await ask("Wie hoch ist die Miete?");
  expect(await screen.findByText("780 Euro [1].")).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Mietbrief" })).toHaveAttribute("href", "/dokumente/12");
  expect(screen.getByText("· Seite 2")).toBeInTheDocument();

  answerWith({ type: "text", text: "Bis zum 3." }, done);
  await ask("Und bis wann?");
  await screen.findByText("Bis zum 3.");
  expect(vi.mocked(streamAnswer).mock.lastCall?.[0]).toEqual({
    question: "Und bis wann?",
    upload_id: null,
    history: [
      { role: "user", text: "Wie hoch ist die Miete?" },
      { role: "assistant", text: "780 Euro [1]." },
    ],
  });
});

it("zeigt einen verworfenen Vorschlag nach einem Blick in die Suche nicht noch einmal", async () => {
  answerWith({ type: "proposal", task }, done);
  const { user, ask } = open();
  await ask("Hak die Miete ab");
  await user.click(await screen.findByRole("button", { name: "Verwerfen" }));
  await user.click(screen.getByRole("link", { name: "zur Suche" }));
  await user.click(screen.getByRole("link", { name: "zum Chat" }));
  expect(screen.getByText("Hak die Miete ab")).toBeInTheDocument();
  expect(screen.queryByRole("region", { name: "Vorschlag" })).not.toBeInTheDocument();
});

it("übernimmt den Suchbegriff als Frage, schickt ihn aber nicht von selbst ab", () => {
  open("/chat?frage=Kaution");
  expect(screen.getByRole("textbox")).toHaveValue("Kaution");
  expect(streamAnswer).not.toHaveBeenCalled();
});

it("hakt erst nach „Bestätigen“ ab und frischt dann die Aufgaben auf", async () => {
  vi.mocked(completeTask).mockResolvedValue({});
  answerWith({ type: "proposal", task }, { type: "text", text: "Bitte bestätigen." }, done);
  const { user, ask, invalidate } = open();
  await ask("Hak die Miete ab");
  const proposal = await screen.findByRole("region", { name: "Vorschlag" });
  expect(completeTask).not.toHaveBeenCalled();
  await user.click(within(proposal).getByRole("button", { name: "Bestätigen" }));
  expect(await within(proposal).findByText("Abgehakt")).toBeInTheDocument();
  expect(vi.mocked(completeTask).mock.lastCall?.[0]).toBe(7);
  expect(invalidate).toHaveBeenCalledWith({ queryKey: ["tasks"] });
});

it("zeigt die Aufgaben aus dem Werkzeug und meldet einen Fehler mitten in der Antwort", async () => {
  answerWith(
    { type: "tasks", title: "Diese Woche fällig", tasks: [task], overdue: 2 },
    { type: "error", detail: "LM Studio ist aus.", code: "chat_unavailable" },
  );
  const { ask } = open();
  await ask("Was muss ich diese Woche erledigen?");
  expect(await screen.findByText("LM Studio ist aus.")).toBeInTheDocument();
  expect(screen.getByText("Miete zahlen")).toBeInTheDocument();
  expect(screen.getByText(/2 überfällige Aufgaben/)).toBeInTheDocument();
});

it("befragt nur ein Dokument, bis man die Beschränkung aufhebt", async () => {
  vi.mocked(getChatDocument).mockResolvedValue(letter);
  answerWith({ type: "text", text: "Ja." }, done);
  const { user, ask } = open("/chat?upload=5");
  expect(await screen.findByText("Mietbrief")).toBeInTheDocument();
  await ask("Worum geht es?");
  await screen.findByText("Ja.");
  expect(vi.mocked(streamAnswer).mock.lastCall?.[0].upload_id).toBe(5);

  await user.click(screen.getByRole("button", { name: "Alle Dokumente fragen" }));
  answerWith(done);
  await ask("Und sonst?");
  await waitFor(() => expect(streamAnswer).toHaveBeenCalledTimes(2));
  expect(vi.mocked(streamAnswer).mock.lastCall?.[0]).toMatchObject({ upload_id: null, history: [] });
});
