import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SessionContext } from "@/components/SessionContext";
import type { Me, Permission } from "@/lib/api";
import { ChatView } from "./ChatView";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));

function me(permissions: Permission[]): Me {
  return {
    user: {
      user_id: 1,
      username: "admin01",
      full_name: "Test Admin",
      email: "admin@example.com",
      role: "admin",
      region_scope: null,
      brand_scope: null,
      status: "active",
    },
    permissions,
  };
}

function sse(event: string, data: object): string {
  return `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
}

const WEST_TOOL = sse("tool", {
  name: "get_total_sales",
  arguments: { region: "West" },
  label: "get_total_sales(region=West)",
  ok: true,
});
const DONE = sse("done", { input_tokens: 1, output_tokens: 2 });

/**
 * A chat reply the test sends piece by piece with `push`, so it can check
 * the page between tokens. Aborting the request ends it, like a real fetch.
 */
class FakeStream {
  private controller!: ReadableStreamDefaultController<Uint8Array>;
  readonly body = new ReadableStream<Uint8Array>({
    start: (controller) => {
      this.controller = controller;
    },
  });

  push(text: string) {
    this.controller.enqueue(new TextEncoder().encode(text));
  }

  end() {
    this.controller.close();
  }

  abort() {
    this.controller.error(new DOMException("Aborted", "AbortError"));
  }
}

let stream: FakeStream;
type FetchMock = ReturnType<
  typeof vi.fn<(url: string, init: RequestInit) => Promise<Response>>
>;
let fetchMock: FetchMock; // chat questions only
let warmUpMock: FetchMock;

beforeEach(() => {
  stream = new FakeStream();
  fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
    init.signal?.addEventListener("abort", () => stream.abort());
    return new Response(stream.body, {
      headers: { "Content-Type": "text/event-stream" },
    });
  });
  warmUpMock = vi.fn(async () => new Response(null, { status: 202 }));
  vi.stubGlobal("fetch", (url: string, init: RequestInit) =>
    url.endsWith("/chat/warmup") ? warmUpMock(url, init) : fetchMock(url, init),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderChat(permissions: Permission[] = ["use_ai_chat"]) {
  render(
    <SessionContext value={me(permissions)}>
      <ChatView />
    </SessionContext>,
  );
}

async function ask(text: string) {
  await userEvent.type(screen.getByLabelText("Your message"), text);
  await userEvent.click(screen.getByRole("button", { name: "Send" }));
}

function sentMessages(call = 0) {
  return JSON.parse(fetchMock.mock.calls[call][1].body as string).messages;
}

describe("ChatView", () => {
  it("shows the reply token by token, without the tool it used", async () => {
    renderChat();
    await ask("What are the total sales in the West?");

    expect(sentMessages()).toEqual([
      { role: "user", content: "What are the total sales in the West?" },
    ]);
    expect(await screen.findByText(/Thinking/)).toBeInTheDocument();

    stream.push(WEST_TOOL + sse("token", { text: "West: " }));
    expect(await screen.findByText("West:")).toBeInTheDocument();
    expect(screen.queryByText(/get_total_sales|tool/i)).not.toBeInTheDocument();

    stream.push(sse("token", { text: "₹18,726,486.86" }));
    expect(await screen.findByText("West: ₹18,726,486.86")).toBeInTheDocument();

    stream.push(DONE);
    stream.end();
    expect(await screen.findByRole("button", { name: "Send" })).toBeVisible();
    expect(screen.queryByText(/Thinking/)).not.toBeInTheDocument();
  });

  it("shows the same table once and drops a table the model repeats in words", async () => {
    renderChat();
    await ask("Net sales by region?");
    const result = sse("sql_result", {
      sql: "SELECT region, SUM(net_value) AS net_sales FROM v_sales_scoped GROUP BY 1",
      explanation: ["Calculates net sales for each region."],
      columns: ["region", "net_sales"],
      rows: [
        ["West", 300],
        ["North", 200],
      ],
      row_count: 2,
      duration_ms: 5,
      truncated: false,
      chart: null,
    });
    stream.push(
      result +
        result +
        sse("token", {
          text: "West leads.\n\n| Region | Net sales |\n| --- | --- |\n| West | ₹300 |",
        }) +
        DONE,
    );
    stream.end();
    expect(await screen.findByText("West leads.")).toBeInTheDocument();
    expect(screen.getAllByRole("table")).toHaveLength(1);
    expect(screen.getAllByText("How this was worked out")).toHaveLength(1);
  });

  it("keeps a table the model writes when no query ran", async () => {
    renderChat();
    await ask("Compare the credit terms");
    stream.push(
      sse("token", {
        text: "Here they are.\n\n| Channel | Days |\n| --- | --- |\n| Modern Trade | 45 |",
      }) + DONE,
    );
    stream.end();
    expect(await screen.findByText("Here they are.")).toBeInTheDocument();
    expect(screen.getByRole("table")).toBeInTheDocument();
  });

  it("shows the SQL, the result table and the chart before the answer", async () => {
    renderChat();
    await ask("Show monthly net sales for Kesh King");

    stream.push(
      sse("tool", {
        name: "run_sql",
        arguments: {},
        label: "run_sql",
        ok: true,
      }) +
        sse("sql_result", {
          sql: "SELECT to_char(invoice_date, 'YYYY-MM') AS month, SUM(net_value) AS net_sales FROM v_sales_scoped GROUP BY 1",
          columns: ["month", "net_sales"],
          rows: [
            ["2026-04", 464383.64],
            ["2026-05", 539280.42],
          ],
          row_count: 2,
          duration_ms: 15,
          truncated: false,
          chart: { kind: "line", x: "month", y: "net_sales" },
        }),
    );

    expect(
      await screen.findByText("How this was worked out"),
    ).toBeInTheDocument();
    expect(screen.getByText(/SELECT to_char/)).toBeInTheDocument();
    expect(
      screen.getByRole("table", { name: /Result of the query: 2 rows/ }),
    ).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "Apr 2026" })).toBeInTheDocument();
    expect(
      screen.getByRole("cell", { name: "4,64,383.64" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("figure", { name: "Chart of net sales by month" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/Thinking/)).toBeInTheDocument(); // words still to come

    stream.push(sse("token", { text: "Sales peaked in May 2026." }) + DONE);
    stream.end();
    const answer = await screen.findByText("Sales peaked in May 2026.");
    // The words come after the table, as question, SQL, result, explanation.
    const table = screen.getByRole("table");
    expect(
      table.compareDocumentPosition(answer) & Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
  });

  it("Stop cancels the request and keeps the text so far", async () => {
    renderChat();
    await ask("Total sales?");
    stream.push(sse("token", { text: "The total" }));
    expect(await screen.findByText("The total")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Stop" }));

    const signal = fetchMock.mock.calls[0][1].signal!;
    expect(signal.aborted).toBe(true);
    expect(await screen.findByText("Stopped.")).toBeInTheDocument();
    expect(screen.getByText("The total")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Send" })).toBeInTheDocument();
  });

  it("sends the earlier messages with the next question", async () => {
    renderChat();
    await ask("Hi");
    stream.push(sse("token", { text: "Hello!" }) + DONE);
    stream.end();
    await screen.findByRole("button", { name: "Send" });

    stream = new FakeStream();
    await ask("West total?");

    expect(sentMessages(1)).toEqual([
      { role: "user", content: "Hi" },
      { role: "assistant", content: "Hello!" },
      { role: "user", content: "West total?" },
    ]);
  });

  it("sends a suggested question when it is clicked", async () => {
    renderChat();
    await userEvent.click(
      screen.getByRole("button", {
        name: /What are the total sales in the West region\?/,
      }),
    );

    expect(sentMessages()).toEqual([
      { role: "user", content: "What are the total sales in the West region?" },
    ]);
    expect(screen.getByLabelText("Your message")).toHaveFocus();
    expect(
      screen.queryByText("What would you like to know?"),
    ).not.toBeInTheDocument();
  });

  it("suggests nothing until it knows what the user may see", () => {
    render(<ChatView />);
    expect(
      screen.queryByRole("button", { name: /total sales/ }),
    ).not.toBeInTheDocument();
  });

  it("loads the model as soon as the page opens, and carries on if it fails", async () => {
    warmUpMock.mockRejectedValueOnce(new TypeError("offline"));
    renderChat();
    expect(warmUpMock).toHaveBeenCalledTimes(1);
    expect(warmUpMock.mock.calls[0][1].method).toBe("POST");

    await ask("Hi");
    stream.push(sse("token", { text: "Hello!" }) + DONE);
    stream.end();
    expect(await screen.findByText("Hello!")).toBeInTheDocument();
  });

  it("shows an error event from the API", async () => {
    renderChat();
    await ask("Hi");
    stream.push(
      sse("error", {
        code: "LLM_UNAVAILABLE",
        message: "The assistant is not available right now.",
      }),
    );
    stream.end();
    expect(
      await screen.findByText("The assistant is not available right now."),
    ).toBeInTheDocument();
  });

  it("explains a 403 from the API", async () => {
    fetchMock.mockResolvedValueOnce(
      Response.json(
        { error: { code: "PERMISSION_DENIED", message: "No." } },
        { status: 403 },
      ),
    );
    renderChat();
    await ask("Hi");
    expect(
      await screen.findByText("Your role cannot use the assistant."),
    ).toBeInTheDocument();
  });

  it("shows no chat to a role without use_ai_chat", () => {
    renderChat(["view_sales", "view_dashboard"]);
    expect(screen.queryByLabelText("Your message")).not.toBeInTheDocument();
    expect(
      screen.getByText(/Your role cannot use the assistant/),
    ).toBeVisible();
    expect(fetchMock).not.toHaveBeenCalled();
    expect(warmUpMock).not.toHaveBeenCalled();
  });

  it("offers thumbs up and down once the answer is done", async () => {
    renderChat();
    await ask("What are the total sales in the West?");
    stream.push(sse("token", { text: "West: ₹18,726,486.86" }));
    await screen.findByText("West: ₹18,726,486.86");
    // Not while the answer is still coming.
    expect(screen.queryByRole("button", { name: "Good answer" })).toBeNull();

    stream.push(sse("done", { input_tokens: 1, output_tokens: 2, chat_id: 7 }));
    stream.end();
    const good = await screen.findByRole("button", { name: "Good answer" });

    fetchMock.mockImplementationOnce(async () =>
      Response.json({ chat_id: 7, rating: "up" }),
    );
    await userEvent.click(good);
    const [url, init] = fetchMock.mock.calls[1];
    expect(url).toBe("/api/backend/chat/7/feedback");
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body as string)).toEqual({ rating: "up" });
    expect(await screen.findByText("Thanks for the feedback.")).toBeVisible();
    expect(good).toHaveAttribute("aria-pressed", "true");
  });

  it("offers no rating when the answer was not recorded", async () => {
    renderChat();
    await ask("Hi");
    stream.push(
      sse("token", { text: "Hello." }) + sse("done", { chat_id: null }),
    );
    stream.end();
    expect(await screen.findByRole("button", { name: "Send" })).toBeVisible();
    expect(
      screen.queryByRole("group", { name: "Rate this answer" }),
    ).toBeNull();
  });

  it("does not send an empty or too-long message", async () => {
    renderChat();
    const send = screen.getByRole("button", { name: "Send" });
    expect(send).toBeDisabled();

    await userEvent.click(screen.getByLabelText("Your message"));
    await userEvent.paste("x".repeat(4001));
    expect(send).toBeDisabled();
    expect(screen.getByText(/Too long: 4001 of 4000/)).toBeVisible();
    await waitFor(() => expect(fetchMock).not.toHaveBeenCalled());
  });
});

// Week 10, Task 6: citation chips and the passage side panel.
const DAMAGE_TEXT =
  "Goods damaged in transit must be reported within 7 calendar days of delivery.";
const DOC_RESULT = sse("doc_result", {
  query: "damage claim window",
  hits: [
    {
      chunk_id: 17,
      document: "returns_and_claims_policy",
      heading: "Damage in transit",
      chunk_index: 0,
      text: DAMAGE_TEXT,
      score: 0.6,
    },
    {
      chunk_id: 18,
      document: "returns_and_claims_policy",
      heading: "Approval levels",
      chunk_index: 0,
      text: "Up to Rs 25,000: the area sales manager.",
      score: 0.55,
    },
  ],
});

describe("ChatView citation chips", () => {
  it("shows a chip for each passage the answer cites, and none for the rest", async () => {
    renderChat();
    await ask("What is the damage claim window?");
    stream.push(
      DOC_RESULT +
        sse("token", {
          text: "7 calendar days [returns_and_claims_policy, Damage in transit].",
        }) +
        DONE,
    );
    stream.end();

    const sources = await screen.findByRole("list", { name: "Sources" });
    const chips = Array.from(sources.querySelectorAll("button"));
    expect(chips).toHaveLength(1);
    expect(chips[0]).toHaveTextContent("Damage in transit");
    expect(chips[0]).toHaveTextContent("Returns and claims policy");
    expect(screen.queryByText("Approval levels")).not.toBeInTheDocument();
  });

  it("opens the exact passage in a side panel, and Esc closes it", async () => {
    renderChat();
    await ask("What is the damage claim window?");
    stream.push(
      DOC_RESULT +
        sse("token", {
          text: "7 calendar days.\n\nSources: [returns_and_claims_policy, Damage in transit]",
        }) +
        DONE,
    );
    stream.end();

    const chip = await screen.findByRole("button", {
      name: /Damage in transit/,
    });
    expect(chip).toHaveAttribute("aria-expanded", "false");
    await userEvent.click(chip);

    const panel = screen.getByRole("dialog", { name: "Damage in transit" });
    expect(panel).toHaveTextContent(DAMAGE_TEXT);
    expect(panel).toHaveTextContent(
      "[returns_and_claims_policy, Damage in transit]",
    );
    expect(chip).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();

    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(chip).toHaveFocus(); // back where the user was
  });

  it("shows no chips for an answer that cites nothing it found", async () => {
    renderChat();
    await ask("What is the maternity leave policy?");
    stream.push(
      DOC_RESULT +
        sse("token", { text: "I could not find this in the documents." }) +
        DONE,
    );
    stream.end();
    expect(
      await screen.findByText("I could not find this in the documents."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("list", { name: "Sources" }),
    ).not.toBeInTheDocument();
  });
});
