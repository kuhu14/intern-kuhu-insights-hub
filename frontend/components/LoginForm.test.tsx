import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { goTo } from "@/lib/navigate";
import { LoginForm } from "./LoginForm";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));
vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(window.location.search),
}));

let loginStatus: number;
let loginBody: string | null;

beforeEach(() => {
  loginStatus = 204;
  loginBody = null;
  vi.mocked(goTo).mockClear();
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => new Response(loginBody, { status: loginStatus })),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function logIn(url: string) {
  window.history.replaceState(null, "", url);
  render(<LoginForm />);
  await userEvent.type(screen.getByLabelText("Username"), "rm_north");
  await userEvent.type(screen.getByLabelText("Password"), "secret");
  await userEvent.click(screen.getByRole("button", { name: "Log in" }));
}

describe("LoginForm", () => {
  it("posts to our route handler, then opens the ?next= page", async () => {
    await logIn("/login?next=%2Fsales%3Fregion%3DNorth");

    expect(fetch).toHaveBeenCalledWith(
      "/api/auth/login",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({ username: "rm_north", password: "secret" }),
      }),
    );
    expect(goTo).toHaveBeenCalledWith("/sales?region=North");
  });

  it("never follows ?next= to another site", async () => {
    await logIn("/login?next=https%3A%2F%2Fevil.example");
    expect(goTo).toHaveBeenCalledWith("/");
  });

  it.each([
    [401, "Wrong username or password."],
    [403, "This account is disabled. Ask an admin to enable it."],
    [429, "Too many failed attempts. Wait a minute, then try again."],
  ])("explains a %i and stays on the page", async (status, message) => {
    loginStatus = status;
    await logIn("/login");

    expect(await screen.findByRole("alert")).toHaveTextContent(message);
    expect(goTo).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Log in" })).toBeEnabled();
  });

  it("says a new account is waiting for approval", async () => {
    loginStatus = 403;
    loginBody = JSON.stringify({
      error: { code: "ACCOUNT_PENDING", message: "pending" },
    });
    await logIn("/login");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "waiting for an admin to approve it",
    );
  });

  it("confirms a sign-up and fills in the new username", () => {
    window.history.replaceState(null, "", "/login?registered=asha_rao");
    render(<LoginForm />);

    expect(screen.getByRole("status")).toHaveTextContent("Account created");
    expect(screen.getByLabelText("Username")).toHaveValue("asha_rao");
  });
});
