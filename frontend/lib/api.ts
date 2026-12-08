import type { components, paths } from "./api-types";

type Schemas = components["schemas"];

// Friendly names for the generated types.
export type Region = Schemas["Region"];
export type Channel = Schemas["Channel"];
export type SaleItem = Schemas["SaleItem"];
export type SalesPage = Schemas["SalesPage"];
export type SalesSummary = Schemas["SalesSummary"];
export type Sku = Schemas["Sku"];
export type Distributor = Schemas["Distributor"];
export type Kpis = Schemas["Kpis"];

// Only GET paths that answer with JSON: not POST /auth/login (called from the
// server) and not the CSV download.
type Path = {
  [P in keyof paths]: paths[P] extends {
    get: { responses: { 200: { content: { "application/json": unknown } } } };
  }
    ? P
    : never;
}[keyof paths];
type Query<P extends Path> = paths[P]["get"]["parameters"]["query"];
type Body<P extends Path> =
  paths[P]["get"]["responses"][200]["content"]["application/json"];

export type SalesQuery = NonNullable<Query<"/sales">>;
export type SummaryQuery = NonNullable<Query<"/sales/summary">>;
export type KpisQuery = NonNullable<Query<"/kpis">>;

/** A failed API call. `status` is 0 when the API could not be reached. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

function isErrorResponse(body: unknown): body is Schemas["ErrorResponse"] {
  if (typeof body !== "object" || body === null || !("error" in body)) {
    return false;
  }
  const { error } = body;
  return (
    typeof error === "object" &&
    error !== null &&
    "code" in error &&
    typeof error.code === "string" &&
    "message" in error &&
    typeof error.message === "string"
  );
}

function buildUrl(path: Path, query: object = {}): string {
  const baseUrl = process.env.NEXT_PUBLIC_API_URL;
  if (!baseUrl) {
    throw new ApiError(
      0,
      "API_URL_MISSING",
      "NEXT_PUBLIC_API_URL is not set. Copy .env.example to .env.local.",
    );
  }
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    // Skip filters that are not set; keep real values such as `false`.
    if (value !== undefined && value !== null && value !== "") {
      params.set(name, String(value));
    }
  }
  const queryString = params.toString();
  const url = `${baseUrl.replace(/\/+$/, "")}${path}`;
  return queryString ? `${url}?${queryString}` : url;
}

async function get<P extends Path>(
  path: P,
  query?: Query<P>,
  signal?: AbortSignal,
): Promise<Body<P>> {
  const url = buildUrl(path, query);

  let response: Response;
  let body: unknown;
  try {
    response = await fetch(url, { signal });
    // An error page may not be JSON; the status code is enough in that case.
    body = response.ok
      ? await response.json()
      : await response.json().catch(() => null);
  } catch (error) {
    // A cancelled request is not a failure, so pass it on unchanged.
    if (signal?.aborted) throw error;
    throw new ApiError(0, "NETWORK_ERROR", "The API could not be reached.");
  }

  if (!response.ok) {
    if (isErrorResponse(body)) {
      throw new ApiError(response.status, body.error.code, body.error.message);
    }
    throw new ApiError(
      response.status,
      "HTTP_ERROR",
      `The API returned status ${response.status}.`,
    );
  }
  return body as Body<P>;
}

export const api = {
  sales: (query?: SalesQuery, signal?: AbortSignal) =>
    get("/sales", query, signal),
  salesSummary: (query?: SummaryQuery, signal?: AbortSignal) =>
    get("/sales/summary", query, signal),
  kpis: (query?: KpisQuery, signal?: AbortSignal) =>
    get("/kpis", query, signal),
  regions: (signal?: AbortSignal) => get("/regions", undefined, signal),
  brands: (signal?: AbortSignal) => get("/brands", undefined, signal),
  skus: (signal?: AbortSignal) => get("/skus", undefined, signal),
  distributors: (signal?: AbortSignal) =>
    get("/distributors", undefined, signal),
};
