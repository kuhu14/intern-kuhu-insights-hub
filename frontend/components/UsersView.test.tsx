import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Me, User } from "@/lib/api";
import { SessionContext } from "./SessionContext";
import { UsersView } from "./UsersView";

function user(user_id: number, username: string, status: User["status"]): User {
  return {
    user_id,
    username,
    full_name: `Name ${username}`,
    email: `${username}@example.com`,
    role: "viewer",
    region_scope: null,
    brand_scope: null,
    status,
  };
}

const ADMIN = { ...user(1, "admin01", "active"), role: "admin" };
const SESSION: Me = { user: ADMIN, permissions: ["manage_users"] };
let users: User[];

beforeEach(() => {
  users = [
    ADMIN,
    user(13, "viewer01", "active"),
    user(15, "disabled01", "disabled"),
    user(17, "asha", "pending"),
  ];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      if (init?.method === "PATCH") {
        const id = Number(url.split("/").at(-2));
        const { status } = JSON.parse(String(init.body));
        users = users.map((u) => (u.user_id === id ? { ...u, status } : u));
        return Response.json(users.find((u) => u.user_id === id));
      }
      return Response.json(users);
    }),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderView() {
  render(
    <SessionContext value={SESSION}>
      <UsersView />
    </SessionContext>,
  );
}

describe("UsersView", () => {
  it("lists sign-ups waiting for approval apart from the table", async () => {
    renderView();

    const waiting = await screen.findByRole("region", {
      name: "Waiting for approval (1)",
    });
    expect(within(waiting).getByText("asha@example.com")).toBeInTheDocument();
    expect(
      within(screen.getByRole("table")).queryByText("asha"),
    ).not.toBeInTheDocument();
    // You cannot disable yourself.
    expect(
      screen.queryByRole("button", { name: "Disable admin01" }),
    ).not.toBeInTheDocument();
  });

  it("approves a pending account", async () => {
    renderView();
    await userEvent.click(
      await screen.findByRole("button", { name: "Approve asha" }),
    );

    expect(fetch).toHaveBeenCalledWith(
      "/api/backend/admin/users/17/status",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({ status: "active" }),
      }),
    );
    expect(await screen.findByText("asha was approved.")).toBeInTheDocument();
    expect(
      await screen.findByRole("button", { name: "Disable asha" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("region")).not.toBeInTheDocument();
  });

  it("rejects a pending account by disabling it", async () => {
    renderView();
    await userEvent.click(
      await screen.findByRole("button", { name: "Reject asha" }),
    );

    expect(fetch).toHaveBeenCalledWith(
      "/api/backend/admin/users/17/status",
      expect.objectContaining({ body: JSON.stringify({ status: "disabled" }) }),
    );
    expect(await screen.findByText("asha was rejected.")).toBeInTheDocument();
  });
});
