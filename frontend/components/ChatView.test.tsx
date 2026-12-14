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
let fetchMock: ReturnType<typeof vi.fn>;

beforeEach(() => {
  stream = new FakeStream();
  fetchMock = vi.fn(async (_url: string, init: RequestInit) => {
    init.signal?.addEventListener("abort", () => stream.abort());
    return new Response(stream.body, {
      headers: { "Content-Type": "text/event-stream" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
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
  return JSON.parse(fetchMock.mock.calls[call][1].body).messages;
}

describe("ChatView", () => {
  it("shows the reply token by token, with the tool it used", async () => {
    renderChat();
    await ask("What are the total sales in the West?");

    expect(sentMessages()).toEqual([
      { role: "user", content: "What are the total sales in the West?" },
    ]);
    expect(await screen.findByText(/Thinking/)).toBeInTheDocument();

    stream.push(WEST_TOOL + sse("token", { text: "West: " }));
    expect(
      await screen.findByText("get_total_sales(region=West)"),
    ).toBeInTheDocument();
    expect(screen.getByText(/Used tool:/)).toHaveTextContent(
      "Used tool: get_total_sales(region=West)",
    );
    expect(await screen.findByText("West:")).toBeInTheDocument();

    stream.push(sse("token", { text: "₹18,726,486.86" }));
    expect(await screen.findByText("West: ₹18,726,486.86")).toBeInTheDocument();

    stream.push(DONE);
    stream.end();
    expect(await screen.findByRole("button", { name: "Send" })).toBeVisible();
    expect(screen.queryByText(/Thinking/)).not.toBeInTheDocument();
  });

  it("Stop cancels the request and keeps the text so far", async () => {
    renderChat();
    await ask("Total sales?");
    stream.push(sse("token", { text: "The total" }));
    expect(await screen.findByText("The total")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Stop" }));

    const signal: AbortSignal = fetchMock.mock.calls[0][1].signal;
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

  it("marks a tool that returned an error", async () => {
    renderChat();
    await ask("West total?");
    stream.push(
      sse("tool", {
        name: "get_total_sales",
        arguments: { region: "West" },
        label: "get_total_sales(region=West)",
        ok: false,
      }) + DONE,
    );
    stream.end();
    expect(await screen.findByText(/it returned an error/)).toBeInTheDocument();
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
