import { NextResponse, type NextRequest } from "next/server";
import {
  backendUrl,
  errorJson,
  SESSION_COOKIE,
  sessionCookieOptions,
} from "@/lib/backend";

/**
 * POST /api/auth/login: checks the password with the API, then keeps the
 * token in an httpOnly cookie. The token is never sent to page JavaScript;
 * the browser only gets 204 and the cookie.
 */
export async function POST(request: NextRequest) {
  let upstream: Response;
  try {
    upstream = await fetch(backendUrl("/auth/login"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: await request.text(),
    });
  } catch {
    return errorJson(502, "NETWORK_ERROR", "The API could not be reached.");
  }

  if (!upstream.ok) {
    // Pass the API's error on: 401, 403 (disabled), 422 or 429 (+ Retry-After).
    const response = new NextResponse(await upstream.text(), {
      status: upstream.status,
      headers: { "Content-Type": "application/json" },
    });
    const retryAfter = upstream.headers.get("Retry-After");
    if (retryAfter) response.headers.set("Retry-After", retryAfter);
    // A failed login also ends any older session in this browser.
    response.cookies.delete(SESSION_COOKIE);
    return response;
  }

  const { access_token, expires_in } = (await upstream.json()) as {
    access_token: string;
    expires_in: number;
  };
  const response = new NextResponse(null, { status: 204 });
  response.cookies.set(
    SESSION_COOKIE,
    access_token,
    sessionCookieOptions(expires_in),
  );
  return response;
}
