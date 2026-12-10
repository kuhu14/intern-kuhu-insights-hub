import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "@/lib/api";
import { safeNextPath } from "@/lib/auth";
import { goTo } from "@/lib/navigate";

vi.mock("@/lib/navigate", () => ({ goTo: vi.fn() }));

beforeEach(() => {
  vi.mocked(goTo).mockClear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("safeNextPath", () => {
  it.each([
    ["/sales?region=West", "/sales?region=West"],
    ["/dashboard", "/dashboard"],
    [null, "/"],
    ["", "/"],
    ["https://evil.example", "/"],
    ["//evil.example", "/"],
    ["/\\evil.example", "/"],
  ])("%s -> %s", (next, expected) => {
    expect(safeNextPath(next)).toBe(expected);
  });
});

describe("api client and the session", () => {
  it("calls our own /api/backend route, not the API directly", async () => {
    const fetchMock = vi.fn(async () => Response.json(["North"]));
    vi.stubGlobal("fetch", fetchMock);

    await api.regions();

    expect(fetchMock).toHaveBeenCalledWith("/api/backend/regions", {
      signal: undefined,
    });
  });

  it("sends the user to /login on a 401 and comes back here afterwards", async () => {
    window.history.replaceState(null, "", "/sales?region=West");
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json(
          { error: { code: "NOT_AUTHENTICATED", message: "Please log in." } },
          { status: 401 },
        ),
      ),
    );

    await expect(api.kpis()).rejects.toBeInstanceOf(ApiError);
    expect(goTo).toHaveBeenCalledWith("/login?next=%2Fsales%3Fregion%3DWest");
  });

  it("does not leave the page on a 403 for an out-of-scope filter", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        Response.json(
          {
            error: {
              code: "OUT_OF_SCOPE",
              message: "You can only see the North region.",
            },
          },
          { status: 403 },
        ),
      ),
    );

    await expect(api.kpis({ region: "West" })).rejects.toThrow(
      "You can only see the North region.",
    );
    expect(goTo).not.toHaveBeenCalled();
  });

  it("builds the CSV link with the filters", () => {
    expect(api.salesExportUrl({ region: "North", order: "desc" })).toBe(
      "/api/backend/sales/export.csv?region=North&order=desc",
    );
  });
});
