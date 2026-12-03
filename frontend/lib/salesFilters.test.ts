import { describe, expect, it } from "vitest";
import { isIsoDate, parseSalesState, toSalesSearch } from "./salesFilters";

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
    });
  });

  it("ignores values that are not valid", () => {
    const search =
      "region=Mars&channel=x&date_from=2025-02-30&date_to=abc&is_return=maybe&page=-3";

    expect(parseSalesState(search)).toEqual({ filters: {}, page: 1 });
  });
});

describe("toSalesSearch", () => {
  it("gives back the same query string that was read", () => {
    const search = "region=South&brand=Fair+and+Handsome&is_return=true&page=2";

    expect(toSalesSearch(parseSalesState(search))).toBe(search);
  });

  it("leaves out unset filters and page 1", () => {
    expect(toSalesSearch({ filters: {}, page: 1 })).toBe("");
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
