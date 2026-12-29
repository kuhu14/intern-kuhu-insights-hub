// @vitest-environment node
import { NextRequest } from "next/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { POST as logout } from "./auth/logout/route";
import { POST as login } from "./auth/login/route";
import { POST as register } from "./auth/register/route";
import {
  GET as backendGet,
  POST as backendPost,
} from "./backend/[...path]/route";
import { proxy } from "@/proxy";

const TOKEN = "header.payload.signature";

function loginRequest(body: object) {
  return new NextRequest("http://localhost:3000/api/auth/login", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

function context(...path: string[]) {
  return { params: Promise.resolve({ path }) };
}

let upstream: ReturnType<typeof vi.fn>;

beforeEach(() => {
  upstream = vi.fn();
  vi.stubGlobal("fetch", upstream);
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("POST /api/auth/login", () => {
  it("keeps the token in an httpOnly cookie and never sends it back", async () => {
    upstream.mockResolvedValue(
      Response.json({
        access_token: TOKEN,
        token_type: "bearer",
        expires_in: 1800,
      }),
    );

    const response = await login(
      loginRequest({ username: "rm_north", password: "x" }),
    );

    expect(response.status).toBe(204);
    expect(await response.text()).toBe("");
    const cookie = response.headers.get("set-cookie") ?? "";
    expect(cookie).toContain(`ih_session=${TOKEN}`);
    expect(cookie).toContain("HttpOnly");
    expect(cookie).toContain("SameSite=lax");
    expect(cookie).toContain("Max-Age=1800");
    expect(upstream).toHaveBeenCalledWith(
      "http://api.test/auth/login",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it.each([
    [401, "INVALID_CREDENTIALS"],
    [403, "ACCOUNT_DISABLED"],
    [429, "TOO_MANY_ATTEMPTS"],
  ])("passes a %i from the API on, with no cookie", async (status, code) => {
    upstream.mockResolvedValue(
      Response.json(
        { error: { code, message: "No." } },
        { status, headers: status === 429 ? { "Retry-After": "42" } : {} },
      ),
    );

    const response = await login(
      loginRequest({ username: "rm_north", password: "wrong" }),
    );

    expect(response.status).toBe(status);
    expect((await response.json()).error.code).toBe(code);
    expect(response.headers.get("set-cookie")).not.toContain(TOKEN);
    if (status === 429) expect(response.headers.get("Retry-After")).toBe("42");
  });
});

describe("POST /api/auth/logout", () => {
  it("deletes the session cookie", () => {
    const cookie = logout().headers.get("set-cookie") ?? "";
    expect(cookie).toMatch(/ih_session=;/);
    expect(cookie).toContain("Expires=Thu, 01 Jan 1970");
  });
});

describe("/api/backend/[...path]", () => {
  it("answers 401 without calling the API when there is no cookie", async () => {
    const request = new NextRequest("http://localhost:3000/api/backend/kpis");
    const response = await backendGet(request, context("kpis"));

    expect(response.status).toBe(401);
    expect((await response.json()).error.code).toBe("NOT_AUTHENTICATED");
    expect(upstream).not.toHaveBeenCalled();
  });

  it("sends the cookie's token to the API as a Bearer header", async () => {
    upstream.mockResolvedValue(Response.json({ row_count: 1316 }));
    const request = new NextRequest(
      "http://localhost:3000/api/backend/sales/summary?region=North",
      { headers: { cookie: `ih_session=${TOKEN}` } },
    );

    const response = await backendGet(request, context("sales", "summary"));

    expect(await response.json()).toEqual({ row_count: 1316 });
    const [url, init] = upstream.mock.calls[0];
    expect(url).toBe("http://api.test/sales/summary?region=North");
    expect(new Headers(init.headers).get("Authorization")).toBe(
      `Bearer ${TOKEN}`,
    );
  });

  it("drops the cookie when the API says the token is no good", async () => {
    upstream.mockResolvedValue(
      Response.json(
        { error: { code: "NOT_AUTHENTICATED", message: "Expired." } },
        { status: 401 },
      ),
    );
    const request = new NextRequest("http://localhost:3000/api/backend/kpis", {
      headers: { cookie: "ih_session=expired.token.here" },
    });

    const response = await backendGet(request, context("kpis"));

    expect(response.status).toBe(401);
    expect(response.headers.get("set-cookie")).toMatch(/ih_session=;/);
  });
});

describe("POST /api/backend/chat", () => {
  it("passes the body on and streams the reply back unchanged", async () => {
    const reply = 'event: token\ndata: {"text": "Hi"}\n\n';
    upstream.mockResolvedValue(
      new Response(reply, {
        headers: { "Content-Type": "text/event-stream" },
      }),
    );
    const body = JSON.stringify({
      messages: [{ role: "user", content: "Hi" }],
    });
    const request = new NextRequest("http://localhost:3000/api/backend/chat", {
      method: "POST",
      body,
      headers: { cookie: `ih_session=${TOKEN}` },
    });

    const response = await backendPost(request, context("chat"));

    expect(await response.text()).toBe(reply);
    expect(response.headers.get("Content-Type")).toBe("text/event-stream");
    // No gzip, so each event reaches the browser at once.
    expect(response.headers.get("Cache-Control")).toBe(
      "no-cache, no-transform",
    );
    const [url, init] = upstream.mock.calls[0];
    expect(url).toBe("http://api.test/chat");
    expect(init).toMatchObject({ method: "POST", body });
    // Stop in the browser cancels the API call too.
    expect(init.signal).toBe(request.signal);
  });
});

describe("route guard (proxy.ts)", () => {
  it("sends a visitor without a session to /login and back afterwards", () => {
    const response = proxy(
      new NextRequest("http://localhost:3000/sales?region=West"),
    );
    expect(response.status).toBe(307);
    expect(response.headers.get("location")).toBe(
      "http://localhost:3000/login?next=%2Fsales%3Fregion%3DWest",
    );
  });

  it("lets a request with a session through", () => {
    const response = proxy(
      new NextRequest("http://localhost:3000/sales", {
        headers: { cookie: `ih_session=${TOKEN}` },
      }),
    );
    expect(response.headers.get("location")).toBeNull();
    expect(response.headers.get("x-middleware-next")).toBe("1");
  });
});

describe("POST /api/auth/register", () => {
  it("passes the sign-up and the browser's address on, and sets no cookie", async () => {
    upstream.mockResolvedValue(
      Response.json({ user: { status: "pending" } }, { status: 201 }),
    );
    const body = JSON.stringify({ username: "asha" });

    const response = await register(
      new NextRequest("http://localhost:3000/api/auth/register", {
        method: "POST",
        body,
        headers: { "x-forwarded-for": "203.0.113.5" },
      }),
    );

    expect(response.status).toBe(201);
    expect(response.headers.get("set-cookie")).toBeNull();
    const [url, init] = upstream.mock.calls[0];
    expect(url).toMatch(/\/auth\/register$/);
    expect(init.body).toBe(body);
    expect(init.headers["X-Forwarded-For"]).toBe("203.0.113.5");
  });

  it("passes on a 429 with its Retry-After", async () => {
    upstream.mockResolvedValue(
      Response.json(
        { error: { code: "TOO_MANY_SIGNUPS", message: "wait" } },
        { status: 429, headers: { "Retry-After": "120" } },
      ),
    );
    const response = await register(
      new NextRequest("http://localhost:3000/api/auth/register", {
        method: "POST",
        body: "{}",
      }),
    );
    expect(response.status).toBe(429);
    expect(response.headers.get("Retry-After")).toBe("120");
  });
});
