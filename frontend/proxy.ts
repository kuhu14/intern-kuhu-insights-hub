import { NextResponse, type NextRequest } from "next/server";
import { SESSION_COOKIE } from "@/lib/backend";

/**
 * Route guard: a page request without the session cookie goes to /login,
 * which brings the user back here after logging in.
 *
 * This only checks that the cookie is there (fast, no API call). Whether the
 * token is valid, and what the user may see, is checked by the API on every
 * request; a 401 from it also sends the user to /login.
 */
export function proxy(request: NextRequest) {
  if (request.cookies.has(SESSION_COOKIE)) return NextResponse.next();

  const loginUrl = new URL("/login", request.url);
  const { pathname, search } = request.nextUrl;
  if (pathname !== "/") loginUrl.searchParams.set("next", pathname + search);
  return NextResponse.redirect(loginUrl);
}

export const config = {
  // Every page except /login and /register. Not the /api route handlers (they
  // answer 401 themselves), not Next.js files, and not the icons and manifest,
  // which the login page and the taskbar need before anyone has logged in.
  matcher: [
    "/((?!login|register|api|_next/static|_next/image|favicon.ico|icon|apple-icon|icons/|manifest.webmanifest).*)",
  ],
};
