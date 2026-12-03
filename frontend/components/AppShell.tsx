"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState, type ReactNode } from "react";

const NAV_LINKS = [
  { href: "/", label: "Home" },
  { href: "/sales", label: "Sales" },
  { href: "/dashboard", label: "Dashboard" },
  { href: "/login", label: "Login" },
] as const;

type AppShellProps = {
  children: ReactNode;
};

/** Header and sidebar around every page. Below 768 px the sidebar is a menu. */
export function AppShell({ children }: AppShellProps) {
  const pathname = usePathname();
  const [menuOpen, setMenuOpen] = useState(false);
  const menuButtonRef = useRef<HTMLButtonElement>(null);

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

  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-2 focus:left-2 focus:z-10 focus:rounded focus:bg-white focus:px-3 focus:py-2"
      >
        Skip to main content
      </a>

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
              d={menuOpen ? "M6 6l12 12M18 6L6 18" : "M4 6h16M4 12h16M4 18h16"}
            />
          </svg>
        </button>
        <Link href="/" className="text-lg font-semibold">
          Insights Hub
        </Link>
      </header>

      <div className="flex flex-1 flex-col md:flex-row">
        <nav
          id="main-nav"
          aria-label="Main"
          className={`${menuOpen ? "block" : "hidden"} shrink-0 border-b border-slate-200 bg-white p-3 md:block md:w-52 md:border-r md:border-b-0`}
        >
          <ul className="flex flex-col gap-1">
            {NAV_LINKS.map(({ href, label }) => {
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

        {/* min-w-0 lets a wide table scroll inside itself, not the whole page */}
        <main
          id="main-content"
          tabIndex={-1}
          className="min-w-0 flex-1 p-4 md:p-6"
        >
          {children}
        </main>
      </div>
    </>
  );
}
