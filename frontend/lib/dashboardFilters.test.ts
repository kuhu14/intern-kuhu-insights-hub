import { describe, expect, it } from "vitest";
import {
  describeFilters,
  parseDashboardFilters,
  toDashboardSearch,
} from "./dashboardFilters";

describe("dashboard filters in the URL", () => {
  it("reads the five dashboard filters and ignores everything else", () => {
    const filters = parseDashboardFilters(
      "region=South&brand=Navratna&channel=Chemist&date_from=2025-04-01" +
        "&date_to=2026-03-31&is_return=true&page=3",
    );
    expect(filters).toEqual({
      region: "South",
      brand: "Navratna",
      channel: "Chemist",
      date_from: "2025-04-01",
      date_to: "2026-03-31",
    });
  });

  it("writes only the set filters, and reads back the same filters", () => {
    const search = toDashboardSearch({
      region: "South",
      channel: "Modern Trade",
    });
    expect(search).toBe("region=South&channel=Modern+Trade");
    expect(parseDashboardFilters(search)).toEqual({
      region: "South",
      channel: "Modern Trade",
      brand: undefined,
      date_from: undefined,
      date_to: undefined,
    });
  });

  it("describes what is shown", () => {
    expect(describeFilters({})).toBe("Showing all sales");
    expect(describeFilters({ region: "South", date_from: "2025-04-01" })).toBe(
      "Showing Region South, 2025-04-01 to the last sale",
    );
  });
});
