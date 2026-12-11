"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import { hasPermission, useSession } from "@/components/SessionContext";
import { ApiError } from "@/lib/api";
import { streamChat, type ChatEvent, type ChatMessage } from "@/lib/chat";

const MAX_LENGTH = 4000; // the API refuses longer messages
const MAX_HISTORY = 20; // the API takes at most 20 messages

type ToolUse = { label: string; ok: boolean };

type Turn = {
  role: ChatMessage["role"];
  content: string;
  tools: ToolUse[];
  // Only for the assistant's turns.
  status?: "waiting" | "streaming" | "done" | "stopped" | "error";
  error?: string;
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
        updateReply((reply) => ({
          ...reply,
          tools: [...reply.tools, { label: event.label, ok: event.ok }],
        }));
        break;
      case "done":
        updateReply((reply) => ({ ...reply, status: "done" }));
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

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = input.trim();
    if (!text || busy || text.length > MAX_LENGTH) return;

    const question: Turn = { role: "user", content: text, tools: [] };
    const messages = history([...turns, question]);
    setTurns((current) => [
      ...current,
      question,
      { role: "assistant", content: "", tools: [], status: "waiting" },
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

  if (session && !hasPermission(session, "use_ai_chat")) {
    return (
      <p className="mt-4 text-slate-700">
        Your role cannot use the assistant. Ask an admin if you need it.
      </p>
    );
  }

  const tooLong = input.length > MAX_LENGTH;

  return (
    <div className="mt-4 flex max-w-3xl flex-col gap-4">
      <div
        ref={logRef}
        role="log"
        aria-label="Conversation"
        aria-busy={busy}
        className="flex max-h-[60vh] min-h-48 flex-col gap-3 overflow-y-auto rounded border border-slate-200 bg-white p-4"
      >
        {turns.length === 0 ? (
          <p className="text-slate-600">
            Ask about total sales, for example &ldquo;What are the total sales
            in the West region?&rdquo;
          </p>
        ) : null}
        {turns.map((turn, index) =>
          turn.role === "user" ? (
            <div
              key={index}
              className="max-w-[85%] self-end rounded bg-blue-100 px-3 py-2 whitespace-pre-wrap text-blue-950"
            >
              <span className="sr-only">You: </span>
              {turn.content}
            </div>
          ) : (
            <div
              key={index}
              className="max-w-[85%] self-start rounded bg-slate-100 px-3 py-2"
            >
              <span className="sr-only">Assistant: </span>
              {turn.tools.map((tool, toolIndex) => (
                <p key={toolIndex} className="text-sm text-slate-600">
                  Used tool: <code>{tool.label}</code>
                  {tool.ok ? null : " (no data: it returned an error)"}
                </p>
              ))}
              {turn.content ? (
                <p className="whitespace-pre-wrap text-slate-900">
                  {turn.content}
                </p>
              ) : null}
              {turn.status === "waiting" ? (
                <p className="text-slate-600">
                  Thinking... the first reply can take up to a minute.
                </p>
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

      <form onSubmit={send} className="flex flex-col gap-2">
        <label htmlFor="chat-input" className="font-medium">
          Your message
        </label>
        <textarea
          id="chat-input"
          rows={3}
          value={input}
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
          className="rounded border border-slate-400 px-3 py-2"
        />
        <p
          id="chat-input-help"
          className={`text-sm ${tooLong ? "font-medium text-red-700" : "text-slate-600"}`}
        >
          {tooLong
            ? `Too long: ${input.length} of ${MAX_LENGTH} characters.`
            : "Enter to send, Shift+Enter for a new line."}
        </p>
        <div className="flex gap-2">
          {busy ? (
            <button
              type="button"
              onClick={stop}
              className="rounded border border-red-700 px-4 py-2 font-medium text-red-700 hover:bg-red-50"
            >
              Stop
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim() || tooLong}
              className="rounded bg-blue-700 px-4 py-2 font-medium text-white hover:bg-blue-800 disabled:opacity-60"
            >
              Send
            </button>
          )}
        </div>
      </form>
    </div>
  );
}
