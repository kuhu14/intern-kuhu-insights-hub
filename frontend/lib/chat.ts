import { ApiError, isErrorResponse } from "@/lib/api";
import { redirectToLogin } from "@/lib/auth";
import type { components } from "./api-types";
import type { DocHit } from "./citations";

export type ChatMessage = components["schemas"]["ChatMessage"];

/** A query the assistant ran: shown with its answer (Week 9). */
export type SqlAnswerData = {
  sql: string;
  // How the figures were worked out, in plain English, one sentence each.
  explanation?: string[];
  columns: string[];
  rows: (string | number | boolean | null)[][];
  row_count: number;
  duration_ms: number;
  truncated: boolean; // LIMIT 200 was added and reached: there may be more rows
  // Two columns, a label and a number: a line over time, bars for names.
  chart: { kind: "line" | "bar"; x: string; y: string } | null;
};

/** The events POST /chat streams back (Server-Sent Events). */
export type ChatEvent =
  | { type: "token"; text: string }
  | {
      type: "tool";
      name: string;
      arguments: Record<string, string>;
      label: string; // e.g. get_total_sales(region=West)
      ok: boolean;
    }
  | {
      type: "done";
      input_tokens: number;
      output_tokens: number;
      duration_ms: number;
      llm_calls: number;
      tool_calls: number;
      // The answer's row in chat_log, for the thumbs up/down (Week 9).
      // null if it could not be recorded.
      chat_id?: number | null;
    }
  | ({ type: "sql_result" } & SqlAnswerData)
  // search_docs ran (Week 10): every passage found, for the citation chips.
  | { type: "doc_result"; query: string; hits: DocHit[] }
  | { type: "error"; code: string; message: string };

const EVENT_TYPES = new Set([
  "token",
  "tool",
  "sql_result",
  "doc_result",
  "done",
  "error",
]);

/**
 * Split streamed text into whole events. An event ends with a blank line;
 * `rest` is the start of an event that has not fully arrived yet.
 */
export function splitEvents(text: string): {
  events: ChatEvent[];
  rest: string;
} {
  const blocks = text.replace(/\r\n/g, "\n").split("\n\n");
  const rest = blocks.pop() ?? "";
  const events: ChatEvent[] = [];
  for (const block of blocks) {
    let type = "";
    let data = "";
    for (const line of block.split("\n")) {
      if (line.startsWith("event:")) type = line.slice(6).trim();
      if (line.startsWith("data:")) data += line.slice(5).trim();
    }
    if (!EVENT_TYPES.has(type) || !data) continue; // not an event we know
    events.push({ type, ...JSON.parse(data) } as ChatEvent);
  }
  return { events, rest };
}

/**
 * Ask the API to load the model, so the first reply comes sooner. A failure is
 * ignored: nothing is lost, and the first question reports any real problem.
 */
export async function warmUpChat(): Promise<void> {
  await fetch("/api/backend/chat/warmup", { method: "POST" }).catch(() => null);
}

/**
 * Send the conversation to POST /chat and call `onEvent` for each event as it
 * arrives. Abort `signal` to stop the reply (the Stop button).
 *
 * Throws ApiError when the request is refused (401, 403, 422) or the API
 * cannot be reached.
 */
export async function streamChat(
  messages: ChatMessage[],
  onEvent: (event: ChatEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch("/api/backend/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages }),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error; // Stop is not a failure
    throw new ApiError(0, "NETWORK_ERROR", "The API could not be reached.");
  }

  if (!response.ok || !response.body) {
    const body: unknown = await response.json().catch(() => null);
    if (response.status === 401) redirectToLogin();
    throw isErrorResponse(body)
      ? new ApiError(response.status, body.error.code, body.error.message)
      : new ApiError(
          response.status,
          "HTTP_ERROR",
          `The API returned status ${response.status}.`,
        );
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return;
    buffer += decoder.decode(value, { stream: true });
    const { events, rest } = splitEvents(buffer);
    buffer = rest;
    events.forEach(onEvent);
  }
}
