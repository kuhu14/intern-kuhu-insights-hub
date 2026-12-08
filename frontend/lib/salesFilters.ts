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

/** A column the table can be sorted by, with the same names the API uses. */
export type SortField = NonNullable<SalesQuery["sort_by"]>;
export type SortOrder = NonNullable<SalesQuery["order"]>;

export type SalesSort = { by: SortField; order: SortOrder };

/** The API's own order: oldest first. */
export const DEFAULT_SORT: SalesSort = { by: "invoice_date", order: "asc" };

/**
 * The first direction when a column is chosen: what people usually want to
 * see first. Newest dates and largest amounts first; names from A to Z.
 */
const FIRST_ORDER: Record<SortField, SortOrder> = {
  invoice_date: "desc",
  distributor_name: "asc",
  sku_name: "asc",
  brand: "asc",
  channel: "asc",
  qty: "desc",
  net_value: "desc",
};

const SORT_FIELDS = Object.keys(FIRST_ORDER) as SortField[];

/** Choosing the sorted column again flips it; another column starts fresh. */
export function nextSort(current: SalesSort, by: SortField): SalesSort {
  if (current.by === by) {
    return { by, order: current.order === "asc" ? "desc" : "asc" };
  }
  return { by, order: FIRST_ORDER[by] };
}

const SORT_NAMES: Record<SortField, [string, "date" | "text" | "number"]> = {
  invoice_date: ["date", "date"],
  distributor_name: ["distributor", "text"],
  sku_name: ["SKU", "text"],
  brand: ["brand", "text"],
  channel: ["channel", "text"],
  qty: ["quantity", "number"],
  net_value: ["net value", "number"],
};

const DIRECTION_NAMES = {
  date: { asc: "oldest first", desc: "newest first" },
  text: { asc: "A to Z", desc: "Z to A" },
  number: { asc: "smallest first", desc: "largest first" },
};

/** The sort in words, e.g. "sorted by net value, largest first". */
export function describeSort({ by, order }: SalesSort): string {
  const [name, kind] = SORT_NAMES[by];
  return `sorted by ${name}, ${DIRECTION_NAMES[kind][order]}`;
}

/** Everything the Sales page keeps in its URL. */
export type SalesState = {
  filters: SalesFilters;
  page: number;
  sort: SalesSort;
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
  const sortBy = SORT_FIELDS.find((field) => field === params.get("sort_by"));
  const order = params.get("order");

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
    sort: {
      by: sortBy ?? DEFAULT_SORT.by,
      order: order === "asc" || order === "desc" ? order : DEFAULT_SORT.order,
    },
  };
}

/** The sort as API query parameters; the default order is left out. */
export function toSortQuery(
  sort: SalesSort,
): Pick<SalesQuery, "sort_by" | "order"> {
  if (sort.by === DEFAULT_SORT.by && sort.order === DEFAULT_SORT.order) {
    return {};
  }
  return { sort_by: sort.by, order: sort.order };
}

/**
 * Write the page state as a query string. Unset filters, page 1 and the
 * default sort are left out.
 */
export function toSalesSearch({ filters, page, sort }: SalesState): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(filters)) {
    if (value !== undefined && value !== null) params.set(name, String(value));
  }
  for (const [name, value] of Object.entries(toSortQuery(sort))) {
    params.set(name, String(value));
  }
  if (page > 1) params.set("page", String(page));
  return params.toString();
}
