"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type FormEvent,
} from "react";
import { hasPermission, useSession } from "@/components/SessionContext";
import { ApiError } from "@/lib/api";
import {
  streamChat,
  warmUpChat,
  type ChatEvent,
  type ChatMessage,
  type SqlAnswerData,
} from "@/lib/chat";
import { chatSuggestions } from "@/lib/chatSuggestions";
import {
  addPassages,
  citedPassages,
  type Citation,
  type DocHit,
} from "@/lib/citations";
import { AnswerFeedback } from "@/components/AnswerFeedback";
import { CitationChips, citationKey } from "@/components/CitationChips";
import { PassagePanel } from "@/components/PassagePanel";
import { ReplyText } from "@/components/ReplyText";
import { SqlAnswer } from "@/components/SqlAnswer";

const MAX_LENGTH = 4000; // the API refuses longer messages
const MAX_HISTORY = 20; // the API takes at most 20 messages

type Turn = {
  role: ChatMessage["role"];
  content: string;
  // Only for the assistant's turns.
  status?: "waiting" | "streaming" | "done" | "stopped" | "error";
  error?: string;
  // The queries the assistant ran for this answer: SQL, rows and chart.
  results?: SqlAnswerData[];
  // The passages search_docs found for this answer (Week 10): the answer's
  // citations of them become chips.
  passages?: DocHit[];
  // The answer's row in chat_log, so the user can rate it.
  chatId?: number | null;
};

const ERROR_MESSAGES: Record<number, string> = {
  0: "The server could not be reached. Try again.",
  403: "Your role cannot use the assistant.",
};

function errorText(error: unknown): string {
  if (error instanceof ApiError) {
    return ERROR_MESSAGES[error.status] ?? error.message;
  }
  return "Something went wrong. Try again.";
}

/** The conversation sent to the API: finished turns with text, newest 20. */
/** Two query results with the same columns and rows are the same table. */
export function sameTable(a: SqlAnswerData, b: SqlAnswerData): boolean {
  return (
    JSON.stringify([a.columns, a.rows]) === JSON.stringify([b.columns, b.rows])
  );
}

function history(turns: Turn[]): ChatMessage[] {
  return turns
    .filter((turn) => turn.content.trim() !== "")
    .map(({ role, content }) => ({ role, content }))
    .slice(-MAX_HISTORY);
}

/** Chat with the assistant. The reply appears token by token as it streams. */
export function ChatView() {
  const session = useSession();
  const [turns, setTurns] = useState<Turn[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const controllerRef = useRef<AbortController | null>(null);
  const logRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);
  // The passage open in the side panel, and the chip that opened it.
  const [openCitation, setOpenCitation] = useState<Citation | null>(null);
  const chipRef = useRef<HTMLButtonElement | null>(null);

  const closePanel = useCallback(() => {
    setOpenCitation(null);
    chipRef.current?.focus(); // back to the chip that opened it
  }, []);

  // Load the model while the user is still reading or typing.
  const canChat = session !== null && hasPermission(session, "use_ai_chat");
  useEffect(() => {
    if (canChat) void warmUpChat();
  }, [canChat]);

  // Leaving the page stops a reply that is still streaming.
  useEffect(() => () => controllerRef.current?.abort(), []);

  // Keep the newest text in view.
  useEffect(() => {
    const log = logRef.current;
    if (log) log.scrollTop = log.scrollHeight;
  }, [turns]);

  /** Change the assistant's reply (always the last turn). */
  function updateReply(change: (reply: Turn) => Turn) {
    setTurns((current) => [...current.slice(0, -1), change(current.at(-1)!)]);
  }

  function handleEvent(event: ChatEvent) {
    switch (event.type) {
      case "token":
        updateReply((reply) => ({
          ...reply,
          status: "streaming",
          content: reply.content + event.text,
        }));
        break;
      case "tool":
        break; // a failed try is not shown; a query that ran comes as sql_result
      case "sql_result":
        // The same table twice in one answer is shown once.
        updateReply((reply) =>
          (reply.results ?? []).some((shown) => sameTable(shown, event))
            ? reply
            : { ...reply, results: [...(reply.results ?? []), event] },
        );
        break;
      case "doc_result":
        updateReply((reply) => ({
          ...reply,
          passages: addPassages(reply.passages ?? [], event.hits),
        }));
        break;
      case "done":
        updateReply((reply) => ({
          ...reply,
          status: "done",
          chatId: event.chat_id ?? null,
        }));
        break;
      case "error":
        updateReply((reply) => ({
          ...reply,
          status: "error",
          error: event.message,
        }));
        break;
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void send(input);
  }

  async function send(message: string) {
    const text = message.trim();
    if (!text || busy || text.length > MAX_LENGTH) return;

    const question: Turn = { role: "user", content: text };
    const messages = history([...turns, question]);
    setTurns((current) => [
      ...current,
      question,
      { role: "assistant", content: "", status: "waiting" },
    ]);
    setInput("");

    const controller = new AbortController();
    controllerRef.current = controller;
    setBusy(true);
    try {
      await streamChat(messages, handleEvent, controller.signal);
      // The stream ended without done or error: the connection was cut.
      updateReply((reply) =>
        reply.status === "done" || reply.status === "error"
          ? reply
          : { ...reply, status: "error", error: "The reply stopped early." },
      );
    } catch (error) {
      updateReply((reply) =>
        controller.signal.aborted
          ? { ...reply, status: "stopped" }
          : { ...reply, status: "error", error: errorText(error) },
      );
    } finally {
      controllerRef.current = null;
      setBusy(false);
    }
  }

  function stop() {
    controllerRef.current?.abort();
  }

  if (session && !canChat) {
    return (
      <p className="mt-4 text-slate-700">
        Your role cannot use the assistant. Ask an admin if you need it.
      </p>
    );
  }

  const tooLong = input.length > MAX_LENGTH;
  const user = session?.user;

  return (
    <>
      {/* Keeps its height while the session loads, so the page does not jump. */}
      <p className="mt-1 min-h-6 text-slate-600">
        {user
          ? `You can ask about ${user.region_scope ? `the ${user.region_scope} region` : "all regions"} and ${user.brand_scope ?? "all brands"}.`
          : null}
      </p>

      <div className="mt-4 flex h-[calc(100dvh-12rem)] min-h-[30rem] max-w-4xl flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white">
        <div
          ref={logRef}
          role="log"
          aria-label="Conversation"
          aria-busy={busy}
          className="flex flex-1 flex-col gap-5 overflow-y-auto p-4 md:p-6"
        >
          {turns.length === 0 ? (
            <div className="mt-auto">
              <h2 className="text-lg font-semibold">
                What would you like to know?
              </h2>
              <p className="mt-1 text-slate-600">
                Pick a question to start, or type your own below.
              </p>
              {/* Only once we know the user: never suggest data they cannot see. */}
              {user ? (
                <ul className="mt-5 grid gap-3 md:grid-cols-3">
                  {chatSuggestions(user).map(({ topic, question }) => (
                    <li key={question}>
                      <button
                        type="button"
                        className="flex h-full w-full flex-col gap-1 rounded-xl bg-slate-100 p-4 text-left hover:bg-blue-100"
                        onClick={() => {
                          // This button disappears, so move the focus first.
                          inputRef.current?.focus();
                          void send(question);
                        }}
                      >
                        <span className="text-sm text-slate-600">{topic}</span>
                        <span className="font-medium">{question}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}
          {turns.map((turn, index) =>
            turn.role === "user" ? (
              <div
                key={index}
                className="max-w-[85%] self-end rounded-2xl rounded-br-md bg-slate-900 px-4 py-2.5 wrap-anywhere whitespace-pre-wrap text-white"
              >
                <span className="sr-only">You: </span>
                {turn.content}
              </div>
            ) : (
              <div
                key={index}
                className={`flex flex-col items-start gap-2 self-start ${turn.results?.length ? "w-full" : "max-w-[85%]"}`}
              >
                <span className="sr-only">Assistant: </span>
                {/* The question's answer in order: SQL, rows, then the words. */}
                {turn.results?.map((result, resultIndex) => (
                  <SqlAnswer key={resultIndex} data={result} />
                ))}
                {/* The answer and its explanation. With a result table above,
                    a table the model wrote too would repeat it: not shown. */}
                {turn.content ? (
                  <ReplyText
                    text={turn.content}
                    hideTables={Boolean(turn.results?.length)}
                  />
                ) : null}
                {/* Week 10: a chip for each passage the answer cites. */}
                {turn.passages?.length ? (
                  <CitationChips
                    citations={citedPassages(turn.content, turn.passages)}
                    openKey={openCitation ? citationKey(openCitation) : null}
                    onOpen={(citation, chip) => {
                      chipRef.current = chip;
                      setOpenCitation(citation);
                    }}
                  />
                ) : null}
                {turn.status === "done" && turn.chatId ? (
                  <AnswerFeedback chatId={turn.chatId} />
                ) : null}
                {turn.status === "waiting" ? (
                  <p className="text-slate-600">Thinking...</p>
                ) : null}
                {turn.status === "stopped" ? (
                  <p className="text-sm text-slate-600">Stopped.</p>
                ) : null}
                {turn.status === "error" ? (
                  <p className="font-medium text-red-700">{turn.error}</p>
                ) : null}
              </div>
            ),
          )}
        </div>

        <form
          onSubmit={handleSubmit}
          className="border-t border-slate-200 bg-slate-50 p-3 md:p-4"
        >
          <label htmlFor="chat-input" className="sr-only">
            Your message
          </label>
          <textarea
            ref={inputRef}
            id="chat-input"
            rows={2}
            value={input}
            placeholder="Type a question about your sales"
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              // Enter sends; Shift+Enter starts a new line.
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                event.currentTarget.form?.requestSubmit();
              }
            }}
            aria-describedby="chat-input-help"
            aria-invalid={tooLong}
            className="block w-full resize-none rounded-xl border border-slate-400 bg-white px-4 py-3 placeholder:text-slate-500"
          />
          <div className="mt-3 flex items-center justify-between gap-3">
            <p
              id="chat-input-help"
              className={`text-sm ${tooLong ? "font-medium text-red-700" : "text-slate-600"}`}
            >
              {tooLong
                ? `Too long: ${input.length} of ${MAX_LENGTH} characters.`
                : "Enter to send, Shift+Enter for a new line."}
            </p>
            {busy ? (
              <button
                type="button"
                onClick={stop}
                className="h-10 shrink-0 rounded-xl border border-red-700 bg-white px-5 font-medium text-red-700 hover:bg-red-50"
              >
                Stop
              </button>
            ) : (
              <button
                type="submit"
                disabled={!input.trim() || tooLong}
                className="h-10 shrink-0 rounded-xl bg-blue-700 px-5 font-medium text-white hover:bg-blue-800 disabled:opacity-60"
              >
                Send
              </button>
            )}
          </div>
        </form>
      </div>
      {openCitation ? (
        <PassagePanel citation={openCitation} onClose={closePanel} />
      ) : null}
    </>
  );
}
