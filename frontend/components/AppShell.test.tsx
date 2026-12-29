import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Me, Permission } from "@/lib/api";
import { goTo } from "@/lib/navigate";
import { AppShell } from "./AppShell";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));
vi.mock("next/navigation", () => ({
  usePathname: () => window.location.pathname,
}));

function me(role: string, permissions: Permission[]): Me {
  return {
    user: {
      user_id: 1,
      username: role,
      full_name: `Test ${role}`,
      email: `${role}@example.com`,
      role,
      region_scope: null,
      brand_scope: null,
      status: "active",
    },
    permissions,
  };
}

const VIEWER = me("viewer", ["view_dashboard", "view_sales"]);
const ADMIN = me("admin", [
  "view_dashboard",
  "view_sales",
  "export_data",
  "use_ai_chat",
  "manage_users",
]);

let session: Me;

beforeEach(() => {
  vi.mocked(goTo).mockClear();
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) =>
      url === "/api/backend/auth/me"
        ? Response.json(session)
        : new Response(null, { status: 204 }),
    ),
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

function renderAt(path: string) {
  window.history.replaceState(null, "", path);
  render(<AppShell>page</AppShell>);
}

async function menuLabels() {
  await screen.findByRole("button", { name: "Log out" });
  const nav = screen.getByRole("navigation", { name: "Main" });
  return within(nav)
    .getAllByRole("link")
    .map((link) => link.textContent);
}

describe("AppShell", () => {
  it("hides Chat and Users from a viewer", async () => {
    session = VIEWER;
    renderAt("/");
    expect(await menuLabels()).toEqual(["Home", "Sales", "Dashboard"]);
  });

  it("shows Chat and Users to an admin", async () => {
    session = ADMIN;
    renderAt("/");
    expect(await menuLabels()).toEqual([
      "Home",
      "Sales",
      "Dashboard",
      "Chat",
      "Users",
    ]);
    expect(screen.getByText("Test admin")).toBeInTheDocument();
    expect(screen.getByText("admin")).toBeInTheDocument(); // the role
    expect(screen.getByText("TA")).toBeInTheDocument(); // the initials
  });

  it("logs out through the route handler, then opens /login", async () => {
    session = VIEWER;
    renderAt("/sales");

    await userEvent.click(
      await screen.findByRole("button", { name: "Log out" }),
    );

    expect(fetch).toHaveBeenCalledWith("/api/auth/logout", { method: "POST" });
    expect(goTo).toHaveBeenCalledWith("/login");
  });

  it("logs the user out once an admin has changed them", async () => {
    session = ADMIN;
    renderAt("/sales");
    await screen.findByRole("button", { name: "Log out" });

    // The admin changed this user: the API now refuses the old session.
    vi.mocked(fetch).mockImplementation(async () =>
      Response.json(
        { error: { code: "NOT_AUTHENTICATED", message: "Log in again." } },
        { status: 401 },
      ),
    );
    // Checked again when the user comes back to the tab.
    document.dispatchEvent(new Event("visibilitychange"));

    await waitFor(() =>
      expect(goTo).toHaveBeenCalledWith("/login?next=%2Fsales"),
    );
  });

  it("shows no menu and asks for no session on /login", () => {
    renderAt("/login");
    expect(screen.queryByRole("navigation")).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  });
});
