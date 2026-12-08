import { describe, expect, it } from "vitest";
import type { SalesSummary } from "@/lib/api";
import { BRAND_PALETTE } from "@/lib/chartColors";
import { toBrandShares } from "./BrandShareChart";
import { toMonthPoints } from "./MonthlyTrendChart";
import { toRegionBars } from "./RegionChart";
import { toSkuBars } from "./TopSkusChart";

/** A /sales/summary answer with the given groups. */
function summary(
  netValue: number,
  groups: [key: string, label: string, netValue: number][],
): SalesSummary {
  return {
    net_value: netValue,
    quantity: 0,
    row_count: groups.length,
    groups: groups.map(([key, label, value]) => ({
      key,
      label,
      net_value: value,
      quantity: 0,
      row_count: 1,
    })),
  };
}

const ALL_BRANDS = [
  "BoroPlus",
  "Dermicool",
  "Fair and Handsome",
  "He",
  "Kesh King",
  "Mentho Plus",
  "Navratna",
  "Zandu",
];

describe("chart data", () => {
  it("gives the trend chart one point per month with readable labels", () => {
    const points = toMonthPoints(
      summary(0, [
        ["2025-04", "2025-04", 3158293.16],
        ["2026-06", "2026-06", 4111652.01],
      ]),
    );
    expect(points).toEqual([
      { month: "Apr 2025", netSales: 3158293.16 },
      { month: "Jun 2026", netSales: 4111652.01 },
    ]);
  });

  it("gives the region and SKU charts names, values and the API's order", () => {
    expect(
      toRegionBars(
        summary(0, [
          ["West", "West", 18726486.86],
          ["East", "East", 11979450.64],
        ]),
      ),
    ).toEqual([
      { region: "West", netSales: 18726486.86 },
      { region: "East", netSales: 11979450.64 },
    ]);

    const skus = toSkuBars(
      summary(0, [["EM-1007", "Kesh King Ayurvedic Oil 200 ml", 3956206.23]]),
    );
    // The chart shows the SKU name, not the code.
    expect(skus).toEqual([
      { sku: "Kesh King Ayurvedic Oil 200 ml", netSales: 3956206.23 },
    ]);
  });

  it("gives each brand its share of the total and a fixed colour", () => {
    const all = toBrandShares(
      summary(60984552.24, [
        ["Navratna", "Navratna", 13977896.17],
        ["Zandu", "Zandu", 12853387.43],
      ]),
      ALL_BRANDS,
    );
    expect(all[0].brand).toBe("Navratna");
    expect(all[0].share).toBeCloseTo(22.92, 2);

    // With a filter Navratna's rank and share change, but not its colour.
    const south = toBrandShares(
      summary(15657120.63, [
        ["Zandu", "Zandu", 4000000],
        ["Navratna", "Navratna", 3366084.21],
      ]),
      ALL_BRANDS,
    );
    const navratna = south.find((share) => share.brand === "Navratna");
    expect(navratna?.color).toBe(all[0].color);
    expect(navratna?.color).toBe(BRAND_PALETTE[ALL_BRANDS.indexOf("Navratna")]);
  });
});
