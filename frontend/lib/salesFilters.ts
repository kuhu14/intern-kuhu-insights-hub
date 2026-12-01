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
