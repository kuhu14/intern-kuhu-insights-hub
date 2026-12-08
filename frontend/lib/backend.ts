/**
 * Server-side helpers for talking to the FastAPI backend.
 *
 * The browser never calls FastAPI and never sees the access token. It calls
 * the Next.js route handlers under /api, which read the token from an httpOnly
 * cookie and add it as "Authorization: Bearer ...".
 */
import { cookies } from "next/headers";

export const SESSION_COOKIE = "ih_session";

/** The FastAPI address plus a path, e.g. http://localhost:8000/sales?page=2. */
export function backendUrl(path: string, search = ""): string {
  const baseUrl = process.env.API_URL;
  if (!baseUrl) {
    throw new Error("API_URL is not set. Copy .env.example to .env.local.");
  }
  return `${baseUrl.replace(/\/+$/, "")}${path}${search}`;
}

/** How the session cookie is stored; it lives exactly as long as the token. */
export function sessionCookieOptions(maxAgeSeconds: number) {
  return {
    httpOnly: true, // page JavaScript (and any injected script) cannot read it
    secure: process.env.NODE_ENV === "production", // HTTPS only, except local dev
    sameSite: "lax" as const, // not sent with POST/PATCH from other sites (CSRF)
    path: "/",
    maxAge: maxAgeSeconds,
  };
}

/** The same error shape as the API: {"error": {"code", "message"}}. */
export function errorJson(status: number, code: string, message: string) {
  return Response.json({ error: { code, message } }, { status });
}

/**
 * GET from the API inside a Server Component, as the logged-in user.
 * Call it inside a <Suspense> boundary: it reads the request's cookies.
 */
export async function serverGet<T>(path: string): Promise<T> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) throw new Error("Not logged in.");
  const response = await fetch(backendUrl(path), {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!response.ok) throw new Error(`The API returned ${response.status}.`);
  return (await response.json()) as T;
}
