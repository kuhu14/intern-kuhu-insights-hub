import { redirectToLogin } from "@/lib/auth";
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
export type Me = Schemas["MeResponse"];
export type User = Schemas["UserOut"];
export type UserStatus = User["status"];
export type Permission = Me["permissions"][number];
export type Rating = Schemas["FeedbackRequest"]["rating"];
export type Feedback = Schemas["FeedbackOut"];
export type AccessOptions = Schemas["AccessOptions"];
export type RoleOption = Schemas["RoleOption"];
export type AccessUpdate = Schemas["AccessUpdate"];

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
export type ExportQuery = NonNullable<
  paths["/sales/export.csv"]["get"]["parameters"]["query"]
>;

// Requests go to our own Next.js route handler, which adds the token from the
// httpOnly session cookie and passes them on to the API.
const API_BASE = "/api/backend";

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

export function isErrorResponse(
  body: unknown,
): body is Schemas["ErrorResponse"] {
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

function buildUrl(path: keyof paths, query: object = {}): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    // Skip filters that are not set; keep real values such as `false`.
    if (value !== undefined && value !== null && value !== "") {
      params.set(name, String(value));
    }
  }
  const queryString = params.toString();
  const url = `${API_BASE}${path}`;
  return queryString ? `${url}?${queryString}` : url;
}

async function request<T>(url: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  let body: unknown;
  try {
    response = await fetch(url, init);
    // An error page may not be JSON; the status code is enough in that case.
    body = response.ok
      ? await response.json()
      : await response.json().catch(() => null);
  } catch (error) {
    // A cancelled request is not a failure, so pass it on unchanged.
    if (init.signal?.aborted) throw error;
    throw new ApiError(0, "NETWORK_ERROR", "The API could not be reached.");
  }

  if (!response.ok) {
    const error = isErrorResponse(body)
      ? new ApiError(response.status, body.error.code, body.error.message)
      : new ApiError(
          response.status,
          "HTTP_ERROR",
          `The API returned status ${response.status}.`,
        );
    // Not logged in any more (expired or tampered token, or the account was
    // disabled): go to the login page.
    if (error.status === 401 || error.code === "ACCOUNT_DISABLED") {
      redirectToLogin();
    }
    throw error;
  }
  return body as T;
}

function get<P extends Path>(
  path: P,
  query?: Query<P>,
  signal?: AbortSignal,
): Promise<Body<P>> {
  return request<Body<P>>(buildUrl(path, query), { signal });
}

export const api = {
  me: (signal?: AbortSignal) => get("/auth/me", undefined, signal),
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
  users: (signal?: AbortSignal) => get("/admin/users", undefined, signal),
  setUserStatus: (userId: number, status: UserStatus) =>
    request<User>(`${API_BASE}/admin/users/${userId}/status`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    }),
  accessOptions: (signal?: AbortSignal) =>
    get("/admin/access-options", undefined, signal),
  /** Role and both scopes together; null scope = every region / brand. */
  setUserAccess: (userId: number, access: AccessUpdate) =>
    request<User>(`${API_BASE}/admin/users/${userId}/access`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(access),
    }),
  /** Thumbs up or down on one chat answer (chatId from the done event). */
  rateAnswer: (chatId: number, rating: Rating) =>
    request<Feedback>(`${API_BASE}/chat/${chatId}/feedback`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rating }),
    }),
  /** A link that downloads the matching sales as a CSV file. */
  salesExportUrl: (query?: ExportQuery) => buildUrl("/sales/export.csv", query),
};
