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
let accessReply: (() => Response) | null;

const OPTIONS = {
  roles: [
    {
      role: "regional_manager",
      description: "Sees only their region",
      permissions: ["view_dashboard", "view_sales", "export_data"],
    },
    {
      role: "viewer",
      description: "Read-only dashboard and sales list",
      permissions: ["view_dashboard", "view_sales"],
    },
  ],
  regions: ["East", "North", "South", "West"],
  brands: ["Navratna", "Zandu"],
};

beforeEach(() => {
  accessReply = null;
  users = [
    ADMIN,
    user(13, "viewer01", "active"),
    user(15, "disabled01", "disabled"),
    user(17, "asha", "pending"),
  ];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string, init?: RequestInit) => {
      if (url.endsWith("/access-options")) return Response.json(OPTIONS);
      if (init?.method === "PATCH" && url.endsWith("/access")) {
        if (accessReply) return accessReply();
        const id = Number(url.split("/").at(-2));
        const body = JSON.parse(String(init.body));
        users = users.map((u) => (u.user_id === id ? { ...u, ...body } : u));
        return Response.json(users.find((u) => u.user_id === id));
      }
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

  it("edits a user's role and scope in a dialog", async () => {
    renderView();
    const user = userEvent.setup();
    const edit = await screen.findByRole("button", {
      name: "Edit access for viewer01",
    });
    await user.click(edit);

    const dialog = screen.getByRole("dialog", {
      name: "Edit access for Name viewer01",
    });
    const role = within(dialog).getByLabelText("Role");
    expect(role).toHaveValue("viewer");
    expect(role).toHaveFocus();
    expect(within(dialog).getByLabelText("Region")).toHaveValue("");
    // Nothing changed yet.
    expect(
      within(dialog).getByRole("button", { name: "Save access" }),
    ).toBeDisabled();

    await user.selectOptions(role, "regional_manager");
    // No region yet: a regional manager would see every region.
    expect(dialog).toHaveTextContent("Without one they see every region.");
    await user.selectOptions(within(dialog).getByLabelText("Region"), "North");
    expect(dialog).not.toHaveTextContent("Without one they see every region.");
    expect(dialog).toHaveTextContent(
      "will have the regional manager role and see the North region and all brands",
    );
    expect(dialog).toHaveTextContent("CSV download");
    expect(dialog).toHaveTextContent("logged out and log in again");

    await user.click(
      within(dialog).getByRole("button", { name: "Save access" }),
    );

    expect(fetch).toHaveBeenCalledWith(
      "/api/backend/admin/users/13/access",
      expect.objectContaining({
        method: "PATCH",
        body: JSON.stringify({
          role: "regional_manager",
          region_scope: "North",
          brand_scope: null,
        }),
      }),
    );
    expect(
      await screen.findByText("viewer01's access was saved."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    // The new scope shows in the row (once for phones, once for wider screens).
    expect(await screen.findAllByText("North")).toHaveLength(2);
    expect(edit).toHaveFocus();
  });

  it("lets the admin set the scope of a pending sign-up first", async () => {
    renderView();
    const user = userEvent.setup();
    await user.click(
      await screen.findByRole("button", { name: "Edit access for asha" }),
    );
    const dialog = screen.getByRole("dialog");
    expect(dialog).toHaveTextContent("stays pending until you approve it");

    await user.selectOptions(within(dialog).getByLabelText("Brand"), "Zandu");
    await user.click(
      within(dialog).getByRole("button", { name: "Save access" }),
    );

    expect(fetch).toHaveBeenCalledWith(
      "/api/backend/admin/users/17/access",
      expect.objectContaining({
        body: JSON.stringify({
          role: "viewer",
          region_scope: null,
          brand_scope: "Zandu",
        }),
      }),
    );
    // Still waiting: saving access does not approve the account.
    expect(
      await screen.findByRole("region", { name: "Waiting for approval (1)" }),
    ).toBeInTheDocument();
  });

  it("closes with Escape and keeps the API's reason on a failure", async () => {
    accessReply = () =>
      Response.json(
        {
          error: {
            code: "CANNOT_CHANGE_OWN_ACCESS",
            message: "You cannot change your own role or scope.",
          },
        },
        { status: 403 },
      );
    renderView();
    const user = userEvent.setup();
    await user.click(
      await screen.findByRole("button", { name: "Edit access for viewer01" }),
    );
    const dialog = screen.getByRole("dialog");
    await user.selectOptions(within(dialog).getByLabelText("Region"), "East");
    await user.click(
      within(dialog).getByRole("button", { name: "Save access" }),
    );

    expect(await within(dialog).findByRole("alert")).toHaveTextContent(
      "You cannot change your own role or scope.",
    );

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("offers no Edit access for the admin's own row", async () => {
    renderView();
    await screen.findByRole("button", { name: "Edit access for viewer01" });
    expect(
      screen.queryByRole("button", { name: "Edit access for admin01" }),
    ).not.toBeInTheDocument();
  });
});
