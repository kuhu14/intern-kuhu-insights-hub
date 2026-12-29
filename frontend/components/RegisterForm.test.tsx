import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { goTo } from "@/lib/navigate";
import { RegisterForm, validate } from "./RegisterForm";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));

const GOOD = {
  username: "Asha_Rao",
  full_name: "Asha Rao",
  email: "asha@example.com",
  password: "correct horse battery",
  confirm: "correct horse battery",
};

let reply: () => Response;

beforeEach(() => {
  reply = () => Response.json({ user: {}, message: "ok" }, { status: 201 });
  vi.mocked(goTo).mockClear();
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => reply()),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function fillIn(values: Partial<typeof GOOD> = {}) {
  const all = { ...GOOD, ...values };
  render(<RegisterForm />);
  const user = userEvent.setup();
  for (const [label, value] of [
    ["Username", all.username],
    ["Full name", all.full_name],
    ["Email", all.email],
    ["Password", all.password],
    ["Confirm password", all.confirm],
  ] as const) {
    if (value) await user.type(screen.getByLabelText(label), value);
  }
  await user.click(screen.getByRole("button", { name: "Create account" }));
}

describe("validate", () => {
  it("accepts good details", () => {
    expect(validate(GOOD)).toEqual({});
  });

  it.each([
    [{ username: "ab" }, "username"],
    [{ username: "has space" }, "username"],
    [{ full_name: " " }, "full_name"],
    [{ email: "asha@example" }, "email"],
    [{ password: "short", confirm: "short" }, "password"],
    [{ password: "my asha_rao pass", confirm: "my asha_rao pass" }, "password"],
    [{ confirm: "something else" }, "confirm"],
  ])("finds the problem in %o", (change, field) => {
    expect(Object.keys(validate({ ...GOOD, ...change }))).toEqual([field]);
  });
});

describe("RegisterForm", () => {
  it("posts the details (not the confirmation) and goes to the login page", async () => {
    await fillIn();

    expect(fetch).toHaveBeenCalledWith(
      "/api/auth/register",
      expect.objectContaining({
        method: "POST",
        body: JSON.stringify({
          username: "Asha_Rao",
          full_name: "Asha Rao",
          email: "asha@example.com",
          password: "correct horse battery",
        }),
      }),
    );
    expect(goTo).toHaveBeenCalledWith("/login?registered=asha_rao");
  });

  it("shows what to fix next to the field and sends nothing", async () => {
    await fillIn({ password: "too short", confirm: "too short" });

    expect(fetch).not.toHaveBeenCalled();
    const password = screen.getByLabelText("Password");
    expect(password).toHaveAttribute("aria-invalid", "true");
    expect(password).toHaveFocus();
    expect(screen.getByText("Use at least 12 characters.")).toBeInTheDocument();
  });

  it("explains a taken username or email", async () => {
    reply = () =>
      Response.json(
        { error: { code: "ALREADY_REGISTERED", message: "taken" } },
        { status: 409 },
      );
    await fillIn();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "already registered",
    );
    expect(goTo).not.toHaveBeenCalled();
    expect(
      screen.getByRole("button", { name: "Create account" }),
    ).toBeEnabled();
  });

  it("shows the API's reason for a 422", async () => {
    reply = () =>
      Response.json(
        {
          error: {
            code: "VALIDATION_ERROR",
            message: "body.email: Enter an email address",
          },
        },
        { status: 422 },
      );
    await fillIn();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "body.email: Enter an email address",
    );
  });

  it("lets the user see the password they typed", async () => {
    render(<RegisterForm />);
    const password = screen.getByLabelText("Password");
    expect(password).toHaveAttribute("type", "password");

    await userEvent.click(
      screen.getByRole("button", { name: "Show password" }),
    );
    expect(password).toHaveAttribute("type", "text");
  });
});
