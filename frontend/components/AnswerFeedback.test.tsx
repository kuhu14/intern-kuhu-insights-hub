import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AnswerFeedback } from "./AnswerFeedback";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));

let fetchMock: ReturnType<
  typeof vi.fn<(url: string, init: RequestInit) => Promise<Response>>
>;

beforeEach(() => {
  fetchMock = vi.fn(async (_url: string, init: RequestInit) =>
    Response.json({
      chat_id: 3,
      rating: JSON.parse(init.body as string).rating,
    }),
  );
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function sentRatings(): string[] {
  return fetchMock.mock.calls.map(
    ([, init]) => JSON.parse(init.body as string).rating,
  );
}

describe("AnswerFeedback", () => {
  it("shows both buttons, neither pressed", () => {
    render(<AnswerFeedback chatId={3} />);
    for (const name of ["Good answer", "Bad answer"]) {
      expect(screen.getByRole("button", { name })).toHaveAttribute(
        "aria-pressed",
        "false",
      );
    }
  });

  it("changes the rating when the other button is pressed", async () => {
    render(<AnswerFeedback chatId={3} />);
    await userEvent.click(screen.getByRole("button", { name: "Good answer" }));
    await userEvent.click(screen.getByRole("button", { name: "Bad answer" }));
    expect(sentRatings()).toEqual(["up", "down"]);
    expect(fetchMock.mock.calls[0][0]).toBe("/api/backend/chat/3/feedback");
    expect(screen.getByRole("button", { name: "Bad answer" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
  });

  it("does not send the same rating twice", async () => {
    render(<AnswerFeedback chatId={3} />);
    const good = screen.getByRole("button", { name: "Good answer" });
    await userEvent.click(good);
    await userEvent.click(good);
    expect(sentRatings()).toEqual(["up"]);
  });

  it("takes the rating back and says so when it cannot be saved", async () => {
    fetchMock.mockImplementationOnce(async () =>
      Response.json(
        { error: { code: "CHAT_NOT_FOUND", message: "You have no answer 3." } },
        { status: 404 },
      ),
    );
    render(<AnswerFeedback chatId={3} />);
    const bad = screen.getByRole("button", { name: "Bad answer" });
    await userEvent.click(bad);
    expect(
      await screen.findByText("Could not save your rating. Try again."),
    ).toBeVisible();
    expect(bad).toHaveAttribute("aria-pressed", "false");
  });
});
