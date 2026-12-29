import { goTo } from "@/lib/navigate";

/**
 * The ?next= page to open after logging in. Only a path on this site is
 * accepted, so a link like /login?next=https://evil.example cannot send the
 * user to another site (an "open redirect").
 */
export function safeNextPath(next: string | null): string {
  if (
    !next ||
    !next.startsWith("/") ||
    next.startsWith("//") ||
    next.startsWith("/\\")
  ) {
    return "/";
  }
  return next;
}

/** Go to /login, then come back to this page after logging in. */
export function redirectToLogin(): void {
  const { pathname, search } = window.location;
  if (pathname === "/login" || pathname === "/register") return;
  const here = pathname + search;
  goTo(here === "/" ? "/login" : `/login?next=${encodeURIComponent(here)}`);
}

/** Delete the session cookie (it is httpOnly, so only the server can). */
export async function logOut(): Promise<void> {
  try {
    await fetch("/api/auth/logout", { method: "POST" });
  } catch {
    // Even if the request failed, leave the app; the cookie expires anyway.
  }
  goTo("/login");
}
