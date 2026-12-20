import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
import { splitEvents, streamChat, type ChatEvent } from "@/lib/chat";
import { goTo } from "@/lib/navigate";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));

function sse(event: string, data: object): string {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

/** A streamed response that arrives in the given pieces. */
function streamOf(...pieces: string[]): Response {
  const encoder = new TextEncoder();
  const body = new ReadableStream<Uint8Array>({
    start(controller) {
      for (const piece of pieces) controller.enqueue(encoder.encode(piece));
      controller.close();
    },
  });
  return new Response(body, {
    headers: { "Content-Type": "text/event-stream" },
  });
}

const QUESTION = [{ role: "user" as const, content: "West total?" }];

beforeEach(() => {
  vi.mocked(goTo).mockClear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("splitEvents", () => {
  it("returns whole events and keeps a half-arrived one for later", () => {
    const text =
      sse("token", { text: "Hi" }) + sse("token", { text: "!" }) + "event: do";
    expect(splitEvents(text)).toEqual({
      events: [
        { type: "token", text: "Hi" },
        { type: "token", text: "!" },
      ],
      rest: "event: do",
    });
  });

  it("reads a sql_result event with its rows and chart", () => {
    const data = {
      sql: "SELECT region, SUM(net_value) AS net FROM v_sales_scoped",
      columns: ["region", "net"],
      rows: [["West", 12445272.73]],
      row_count: 1,
      duration_ms: 12,
      truncated: false,
      chart: null,
    };
    expect(splitEvents(sse("sql_result", data)).events).toEqual([
      { type: "sql_result", ...data },
    ]);
  });

  it("skips events it does not know", () => {
    expect(splitEvents(sse("ping", {})).events).toEqual([]);
  });
});

describe("streamChat", () => {
  it("posts the conversation and reports each event once it is whole", async () => {
    const all =
      sse("tool", {
        name: "get_total_sales",
        arguments: { region: "West" },
        label: "get_total_sales(region=West)",
        ok: true,
      }) +
      sse("token", { text: "₹18,726,486.86" }) +
      sse("done", { input_tokens: 1, output_tokens: 2 });
    // Cut the stream at awkward places, as a network can.
    const fetchMock = vi.fn(async () =>
      streamOf(all.slice(0, 7), all.slice(7, 120), all.slice(120)),
    );
    vi.stubGlobal("fetch", fetchMock);
    const events: ChatEvent[] = [];

    await streamChat(QUESTION, (event) => events.push(event));

    expect(fetchMock).toHaveBeenCalledWith(
      "/api/backend/chat",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ messages: QUESTION }),
      }),
    );
    expect(events.map((event) => event.type)).toEqual([
      "tool",
      "token",
      "done",
    ]);
    expect(events[0]).toMatchObject({ label: "get_total_sales(region=West)" });
    expect(events[1]).toEqual({ type: "token", text: "₹18,726,486.86" });
  });

  it("throws the API's error for a refused request", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json(
          { error: { code: "PERMISSION_DENIED", message: "No." } },
          { status: 403 },
        ),
      ),
    );

    const error = await streamChat(QUESTION, () => {}).catch((e) => e);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 403, code: "PERMISSION_DENIED" });
    expect(goTo).not.toHaveBeenCalled();
  });

  it("sends a logged-out user to /login", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(null, { status: 401 })),
    );
    window.history.replaceState(null, "", "/chat");

    await expect(streamChat(QUESTION, () => {})).rejects.toBeInstanceOf(
      ApiError,
    );
    expect(goTo).toHaveBeenCalledWith("/login?next=%2Fchat");
  });
});

describe("splitEvents doc_result (Week 10)", () => {
  it("passes on the passages search_docs found", () => {
    const hit = {
      chunk_id: 17,
      document: "returns_and_claims_policy",
      heading: "Damage in transit",
      chunk_index: 0,
      text: "Within 7 calendar days.",
      score: 0.6,
    };
    const text = `event: doc_result\ndata: ${JSON.stringify({ query: "damage", hits: [hit] })}\n\n`;
    expect(splitEvents(text).events).toEqual([
      { type: "doc_result", query: "damage", hits: [hit] },
    ]);
  });
});
