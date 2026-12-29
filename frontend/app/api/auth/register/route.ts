import { NextResponse, type NextRequest } from "next/server";
import { backendUrl, errorJson } from "@/lib/backend";

/**
 * POST /api/auth/register: passes a sign-up on to the API.
 *
 * No cookie is set: a new account is pending until an admin approves it, so
 * there is nothing to log in with yet. The browser's address goes along in
 * X-Forwarded-For, so the API's limit of 5 sign-ups an hour counts per person,
 * not for this server as a whole.
 */
export async function POST(request: NextRequest) {
  const forwardedFor = request.headers.get("x-forwarded-for");
  let upstream: Response;
  try {
    upstream = await fetch(backendUrl("/auth/register"), {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...(forwardedFor ? { "X-Forwarded-For": forwardedFor } : {}),
      },
      body: await request.text(),
    });
  } catch {
    return errorJson(502, "NETWORK_ERROR", "The API could not be reached.");
  }

  // 201 with the new (pending) user, or the API's error: 409, 422 or 429.
  const response = new NextResponse(await upstream.text(), {
    status: upstream.status,
    headers: { "Content-Type": "application/json" },
  });
  const retryAfter = upstream.headers.get("Retry-After");
  if (retryAfter) response.headers.set("Retry-After", retryAfter);
  return response;
}
