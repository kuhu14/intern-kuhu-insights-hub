import type { Channel, Region, SalesQuery } from "./api";

export const PAGE_SIZE = 50;

export const REGIONS: readonly Region[] = ["East", "North", "South", "West"];

export const CHANNELS: readonly Channel[] = [
  "Chemist",
  "General Trade",
  "Modern Trade",
];

/** The filters on the Sales page, with the same names the API uses. */
export type SalesFilters = Pick<
  SalesQuery,
  "region" | "brand" | "channel" | "date_from" | "date_to" | "is_return"
>;

/** Everything the Sales page keeps in its URL. */
export type SalesState = {
  filters: SalesFilters;
  page: number;
};

/** True for a real calendar date written as YYYY-MM-DD. */
export function isIsoDate(text: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text) || text.startsWith("0000")) {
    return false;
  }
  const date = new Date(`${text}T00:00:00Z`);
  // The second check rejects days like 2025-02-30, which roll over to March.
  return !Number.isNaN(date.getTime()) && date.toISOString().startsWith(text);
}

/** Read the page state from a query string. Invalid values are ignored. */
export function parseSalesState(search: string): SalesState {
  const params = new URLSearchParams(search);
  const date = (name: string) => {
    const text = params.get(name) ?? "";
    return isIsoDate(text) ? text : undefined;
  };
  const isReturn = params.get("is_return");
  const page = params.get("page") ?? "";

  return {
    filters: {
      region: REGIONS.find((region) => region === params.get("region")),
      brand: params.get("brand") || undefined,
      channel: CHANNELS.find((channel) => channel === params.get("channel")),
      date_from: date("date_from"),
      date_to: date("date_to"),
      is_return:
        isReturn === "true" ? true : isReturn === "false" ? false : undefined,
    },
    page: /^[1-9]\d{0,5}$/.test(page) ? Number(page) : 1,
  };
}

/** Write the page state as a query string. Unset filters and page 1 are left out. */
export function toSalesSearch({ filters, page }: SalesState): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null) params.set(name, String(value));
  }
  if (page > 1) params.set("page", String(page));
  return params.toString();
}
