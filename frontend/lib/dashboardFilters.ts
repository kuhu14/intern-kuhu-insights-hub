import {
  DEFAULT_SORT,
  parseSalesState,
  toSalesSearch,
  type SalesFilters,
} from "@/lib/salesFilters";

/** The dashboard's filters: the Sales page filters without Returns. */
export type DashboardFilters = Pick<
  SalesFilters,
  "region" | "brand" | "channel" | "date_from" | "date_to"
>;

/** Read the dashboard filters from a query string. Invalid values are ignored. */
export function parseDashboardFilters(search: string): DashboardFilters {
  const { region, brand, channel, date_from, date_to } =
    parseSalesState(search).filters;
  return { region, brand, channel, date_from, date_to };
}

/** Write the dashboard filters as a query string. Unset filters are left out. */
export function toDashboardSearch({
  region,
  brand,
  channel,
  date_from,
  date_to,
}: DashboardFilters): string {
  // Only these five names are written, so the URL never carries other values.
  return toSalesSearch({
    filters: { region, brand, channel, date_from, date_to },
    page: 1,
    sort: DEFAULT_SORT,
  });
}

/** A short sentence that says which data the dashboard is showing. */
export function describeFilters(filters: DashboardFilters): string {
  const { region, brand, channel, date_from, date_to } = filters;
  const parts = [
    region && `Region ${region}`,
    brand && `Brand ${brand}`,
    channel && `Channel ${channel}`,
    (date_from || date_to) &&
      `${date_from ?? "the first sale"} to ${date_to ?? "the last sale"}`,
  ].filter(Boolean);
  return parts.length > 0 ? `Showing ${parts.join(", ")}` : "Showing all sales";
}
