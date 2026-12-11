import { NextResponse, type NextRequest } from "next/server";
import { backendUrl, errorJson, SESSION_COOKIE } from "@/lib/backend";

type Context = { params: Promise<{ path: string[] }> };

// Response headers the browser needs; everything else stays behind.
const PASSED_HEADERS = ["Content-Type", "Content-Disposition", "Retry-After"];

/**
 * /api/backend/<path> -> the API's /<path>, as the logged-in user.
 *
 * Reads the token from the httpOnly cookie and sends it as a Bearer header.
 * The API still checks the token, permissions and scope on every call; this
 * handler only carries the token.
 */
async function forward(request: NextRequest, { params }: Context) {
  const token = request.cookies.get(SESSION_COOKIE)?.value;
  if (!token) return errorJson(401, "NOT_AUTHENTICATED", "Please log in.");

  const { path } = await params;
  const url = backendUrl(
    "/" + path.map(encodeURIComponent).join("/"),
    request.nextUrl.search,
  );
  const headers = new Headers({ Authorization: `Bearer ${token}` });
  let body: string | undefined;
  if (request.method === "PATCH" || request.method === "POST") {
    headers.set("Content-Type", "application/json");
    body = await request.text();
  }

  let upstream: Response;
  try {
    // When the browser goes away (the user pressed Stop), cancel the API call
    // too, so a streamed chat reply stops being written.
    upstream = await fetch(url, {
      method: request.method,
      headers,
      body,
      signal: request.signal,
    });
  } catch {
    return errorJson(502, "NETWORK_ERROR", "The API could not be reached.");
  }

  const response = new NextResponse(upstream.body, { status: upstream.status });
  for (const name of PASSED_HEADERS) {
    const value = upstream.headers.get(name);
    if (value) response.headers.set(name, value);
  }
  if (upstream.headers.get("Content-Type")?.startsWith("text/event-stream")) {
    // Send each event as soon as it arrives: "no-transform" stops gzip from
    // holding the stream back.
    response.headers.set("Cache-Control", "no-cache, no-transform");
  }
  // An expired or tampered token: drop it, so the route guard sends the
  // user to /login on their next page.
  if (upstream.status === 401) response.cookies.delete(SESSION_COOKIE);
  return response;
}

export const GET = forward;
export const PATCH = forward;
export const POST = forward;
