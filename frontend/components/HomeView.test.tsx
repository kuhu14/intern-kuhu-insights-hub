import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Me, Permission, User } from "@/lib/api";
import { HomeView } from "./HomeView";
import { SessionContext } from "./SessionContext";

function me(
  role: string,
  permissions: Permission[],
  scope: Partial<User> = {},
): Me {
  return {
    user: {
      user_id: 1,
      username: role,
      full_name: "Harpreet Kaur",
      email: `${role}@example.com`,
      role,
      region_scope: null,
      brand_scope: null,
      status: "active",
      ...scope,
    },
    permissions,
  };
}

beforeEach(() => {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () =>
      Response.json([
        { status: "pending" },
        { status: "pending" },
        { status: "active" },
      ]),
    ),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderAs(session: Me | null) {
  render(
    <SessionContext value={session}>
      <HomeView />
    </SessionContext>,
  );
}

describe("HomeView", () => {
  it("greets the user and says what they can see", () => {
    renderAs(
      me("regional_manager", ["view_dashboard", "view_sales"], {
        region_scope: "North",
      }),
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      /^Good (morning|afternoon|evening), Harpreet$/,
    );
    expect(
      screen.getByText(/can see the North region and all brands/),
    ).toBeInTheDocument();
  });

  it("only shows the sections the role allows", () => {
    renderAs(me("viewer", ["view_dashboard", "view_sales"]));

    expect(screen.getByRole("link", { name: /Dashboard/ })).toHaveAttribute(
      "href",
      "/dashboard",
    );
    expect(screen.getByRole("link", { name: /Sales/ })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /Ask your data/ })).toBeNull();
    expect(screen.queryByRole("link", { name: /Users/ })).toBeNull();
    // A viewer never asks for the user list.
    expect(fetch).not.toHaveBeenCalled();
  });

  it("tells an admin how many sign-ups are waiting", async () => {
    renderAs(me("admin", ["view_dashboard", "manage_users"]));

    expect(
      await screen.findByText("2 new accounts are waiting for approval."),
    ).toBeInTheDocument();
  });

  it("says Welcome before the session has loaded", () => {
    renderAs(null);
    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Welcome",
    );
  });
});
