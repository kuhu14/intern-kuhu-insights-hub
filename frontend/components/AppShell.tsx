"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { LogoMark } from "@/components/AuthCard";
import { hasPermission, SessionContext } from "@/components/SessionContext";
import { api, type Me, type Permission } from "@/lib/api";
import { logOut } from "@/lib/auth";

type NavLink = { href: string; label: string; permission?: Permission };

// A link with a permission is only shown to users whose role has it.
const NAV_LINKS: readonly NavLink[] = [
  { href: "/", label: "Home" },
  { href: "/sales", label: "Sales", permission: "view_sales" },
  { href: "/dashboard", label: "Dashboard", permission: "view_dashboard" },
  { href: "/chat", label: "Chat", permission: "use_ai_chat" },
  { href: "/admin/users", label: "Users", permission: "manage_users" },
];

const AUTH_PAGES = new Set(["/login", "/register"]);

/** How often to check that the session is still valid. */
const SESSION_CHECK_MS = 30_000;

type AppShellProps = {
  children: ReactNode;
};

/** Header and sidebar around every page. Below 768 px the sidebar is a menu. */
export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  // The login and register pages have no menu and no session to check.
  const isLoginPage = AUTH_PAGES.has(pathname);
  const [menuOpen, setMenuOpen] = useState(false);
  const [session, setSession] = useState<Me | null>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);

  // Who is logged in, for the menu. Checked again every 30 seconds and when
  // the tab comes back into view: if an admin changed this user or their role,
  // the API answers 401 and api.me sends the user to /login, even if they are
  // only reading a page.
  useEffect(() => {
    if (isLoginPage) return;
    const controller = new AbortController();
    function checkSession() {
      api
        .me(controller.signal)
        // Keep the old object when nothing changed, so pages do not re-render.
        .then((me) =>
          setSession((old) =>
            JSON.stringify(old) === JSON.stringify(me) ? old : me,
          ),
        )
        .catch(() => {
          // Without it the menu only shows Home; the pages still load.
        });
    }
    function checkWhenVisible() {
      if (document.visibilityState === "visible") checkSession();
    }
    checkSession();
    const timer = window.setInterval(checkSession, SESSION_CHECK_MS);
    document.addEventListener("visibilitychange", checkWhenVisible);
    return () => {
      controller.abort();
      window.clearInterval(timer);
      document.removeEventListener("visibilitychange", checkWhenVisible);
    };
  }, [isLoginPage]);

  // Escape closes the menu and returns the keyboard focus to its button.
  useEffect(() => {
    if (!menuOpen) return;
    function closeOnEscape(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setMenuOpen(false);
      menuButtonRef.current?.focus();
    }
    document.addEventListener("keydown", closeOnEscape);
    return () => document.removeEventListener("keydown", closeOnEscape);
  }, [menuOpen]);

  const links = NAV_LINKS.filter(
    ({ permission }) => !permission || hasPermission(session, permission),
  );

  return (
    <SessionContext value={session}>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-10 focus:rounded focus:bg-white focus:px-3 focus:py-2"
      >
        Skip to main content
      </a>

      {/* The login page shows the name itself and has no menu. */}
      {isLoginPage ? null : (
        <header className="flex h-14 items-center gap-3 border-b border-slate-200 bg-white px-4">
          <button
            ref={menuButtonRef}
            type="button"
            className="flex size-10 items-center justify-center rounded hover:bg-slate-100 md:hidden"
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            aria-expanded={menuOpen}
            aria-controls="main-nav"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            <svg
              aria-hidden="true"
              viewBox="0 0 24 24"
              className="size-6 fill-none stroke-current stroke-2"
            >
              <path
                d={
                  menuOpen ? "M6 6l12 12M18 6L6 18" : "M4 6h16M4 12h16M4 18h16"
                }
              />
            </svg>
          </button>
          <Link
            href="/"
            className="flex items-center gap-2 text-lg font-semibold"
          >
            <LogoMark />
            Insights Hub
          </Link>
          {session ? (
            <div className="ml-auto flex items-center gap-3">
              <span className="hidden items-center gap-2 sm:flex">
                <span
                  aria-hidden="true"
                  className="flex size-8 items-center justify-center rounded-full bg-blue-100 text-xs font-semibold text-blue-900"
                >
                  {initials(session.user.full_name)}
                </span>
                <span className="text-sm leading-tight">
                  <span className="block font-medium">
                    {session.user.full_name}
                  </span>
                  <span className="block text-slate-600 capitalize">
                    {session.user.role.replaceAll("_", " ")}
                  </span>
                </span>
              </span>
              <button
                type="button"
                className="rounded border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-100"
                onClick={logOut}
              >
                Log out
              </button>
            </div>
          ) : null}
        </header>
      )}

      <div className="flex flex-1 flex-col md:flex-row">
        {isLoginPage ? null : (
          <nav
            id="main-nav"
            aria-label="Main"
            className={`${menuOpen ? "block" : "hidden"} shrink-0 border-b border-slate-200 bg-white p-3 md:block md:w-52 md:border-r md:border-b-0`}
          >
            <ul className="flex flex-col gap-1">
              {links.map(({ href, label }) => {
                const isCurrent = pathname === href;
                return (
                  <li key={href}>
                    <Link
                      href={href}
                      aria-current={isCurrent ? "page" : undefined}
                      className={`block rounded px-3 py-2 ${
                        isCurrent
                          ? "bg-blue-100 font-semibold text-blue-900"
                          : "text-slate-700 hover:bg-slate-100"
                      }`}
                      onClick={() => setMenuOpen(false)}
                    >
                      {label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </nav>
        )}

        {/* min-w-0 lets a wide table scroll inside itself, not the whole page */}
        <main
          id="main-content"
          tabIndex={-1}
          className="min-w-0 flex-1 p-4 md:p-6"
        >
          {children}
        </main>
      </div>
    </SessionContext>
  );
}

/** "Ananya Sen" -> "AS". */
function initials(fullName: string): string {
  const parts = fullName.trim().split(/\s+/);
  const letters = parts.length > 1 ? [parts[0], parts.at(-1)!] : parts;
  return letters.map((part) => part[0]?.toUpperCase() ?? "").join("");
}
