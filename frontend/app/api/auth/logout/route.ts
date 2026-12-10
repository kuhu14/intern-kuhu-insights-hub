import { NextResponse } from "next/server";
import { SESSION_COOKIE } from "@/lib/backend";

/** POST /api/auth/logout: deletes the session cookie. */
export function POST() {
  const response = new NextResponse(null, { status: 204 });
  response.cookies.delete(SESSION_COOKIE);
  return response;
}
