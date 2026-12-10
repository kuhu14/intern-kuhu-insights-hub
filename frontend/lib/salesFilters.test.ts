import { describe, expect, it } from "vitest";
import {
  DEFAULT_SORT,
  describeSort,
  isIsoDate,
  nextSort,
  parseSalesState,
  toSalesSearch,
  toSortQuery,
} from "./salesFilters";

describe("parseSalesState", () => {
  it("reads every filter and the page", () => {
    const search =
      "region=West&brand=Navratna&channel=Chemist&date_from=2025-06-01&date_to=2025-06-30&is_return=false&page=3";

    expect(parseSalesState(search)).toEqual({
      filters: {
        region: "West",
        brand: "Navratna",
        channel: "Chemist",
        date_from: "2025-06-01",
        date_to: "2025-06-30",
        is_return: false,
      },
      page: 3,
      sort: DEFAULT_SORT,
    });
  });

  it("ignores values that are not valid", () => {
    const search =
      "region=Mars&channel=x&date_from=2025-02-30&date_to=abc&is_return=maybe&page=-3";

    expect(parseSalesState(search)).toEqual({
      filters: {},
      page: 1,
      sort: DEFAULT_SORT,
    });
  });

  it("reads the sort, and ignores an unknown column or direction", () => {
    expect(parseSalesState("sort_by=net_value&order=desc").sort).toEqual({
      by: "net_value",
      order: "desc",
    });
    expect(parseSalesState("sort_by=password&order=up").sort).toEqual(
      DEFAULT_SORT,
    );
  });
});

describe("toSalesSearch", () => {
  it("gives back the same query string that was read", () => {
    const search =
      "region=South&brand=Fair+and+Handsome&is_return=true&sort_by=qty&order=asc&page=2";

    expect(toSalesSearch(parseSalesState(search))).toBe(search);
  });

  it("leaves out unset filters, page 1 and the default sort", () => {
    expect(toSalesSearch({ filters: {}, page: 1, sort: DEFAULT_SORT })).toBe(
      "",
    );
    expect(toSortQuery(DEFAULT_SORT)).toEqual({});
  });
});

describe("sorting", () => {
  it("starts dates and amounts with the newest or largest, and names at A", () => {
    expect(nextSort(DEFAULT_SORT, "net_value")).toEqual({
      by: "net_value",
      order: "desc",
    });
    expect(nextSort(DEFAULT_SORT, "brand")).toEqual({
      by: "brand",
      order: "asc",
    });
    // Date is already sorted (oldest first), so choosing it flips it.
    expect(nextSort(DEFAULT_SORT, "invoice_date")).toEqual({
      by: "invoice_date",
      order: "desc",
    });
  });

  it("flips the direction when the same column is chosen again", () => {
    const sort = nextSort(DEFAULT_SORT, "qty");
    expect(nextSort(sort, "qty")).toEqual({ by: "qty", order: "asc" });
  });

  it("describes the sort in words", () => {
    expect(describeSort({ by: "net_value", order: "desc" })).toBe(
      "sorted by net value, largest first",
    );
    expect(describeSort({ by: "invoice_date", order: "desc" })).toBe(
      "sorted by date, newest first",
    );
    expect(describeSort({ by: "brand", order: "asc" })).toBe(
      "sorted by brand, A to Z",
    );
  });
});

describe("isIsoDate", () => {
  it.each([
    ["2024-02-29", true],
    ["2025-02-29", false],
    ["2025-13-01", false],
    ["0000-01-01", false],
    ["", false],
  ])("%s -> %s", (text, expected) => {
    expect(isIsoDate(text)).toBe(expected);
  });
});
