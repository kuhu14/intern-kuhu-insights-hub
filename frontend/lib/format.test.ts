import { describe, expect, it } from "vitest";
import {
  formatCount,
  formatMonth,
  formatPercent,
  formatRupees,
  formatRupeesAxis,
  formatRupeesShort,
} from "./format";

// The formatting cases from the Week 6 answer key: [value, tile, hover].
const CASES: [number, string, string][] = [
  [60984552.24, "₹6.10 Cr", "₹6,09,84,552.24"],
  [18726486.86, "₹1.87 Cr", "₹1,87,26,486.86"],
  [11979450.64, "₹1.20 Cr", "₹1,19,79,450.64"],
  [4111652.01, "₹41.12 L", "₹41,11,652.01"],
  [3956206.23, "₹39.56 L", "₹39,56,206.23"],
  [462440.22, "₹4.62 L", "₹4,62,440.22"],
  [99999.99, "₹99,999.99", "₹99,999.99"], // just under 1 lakh: full value
  [100000, "₹1.00 L", "₹1,00,000.00"], // exactly 1 lakh switches to L
  [12345.6, "₹12,345.60", "₹12,345.60"],
  [950, "₹950.00", "₹950.00"],
  [0, "₹0.00", "₹0.00"], // empty-state tiles still show ₹0.00
  [10000000, "₹1.00 Cr", "₹1,00,00,000.00"], // exactly 1 crore switches to Cr
  [9999999.99, "₹100.00 L", "₹99,99,999.99"], // rounds up, still below 1 crore
  [188502.86, "₹1.89 L", "₹1,88,502.86"],
];

describe("tile formatting", () => {
  it.each(CASES)("%d -> %s on the tile, %s on hover", (value, tile, hover) => {
    expect(formatRupeesShort(value)).toBe(tile);
    expect(formatRupees(value)).toBe(hover);
  });

  it("formats quantities, percentages and negative amounts", () => {
    expect(formatCount(568254)).toBe("5,68,254");
    expect(formatPercent(0.31)).toBe("0.31%");
    expect(formatRupeesShort(-250000)).toBe("-₹2.50 L");
    expect(formatRupees(-1127.42)).toBe("-₹1,127.42");
  });
});

describe("chart labels", () => {
  it("writes short rupee axis ticks without trailing zeros", () => {
    expect(formatRupeesAxis(0)).toBe("₹0");
    expect(formatRupeesAxis(50000)).toBe("₹50,000");
    expect(formatRupeesAxis(4000000)).toBe("₹40 L");
    expect(formatRupeesAxis(15000000)).toBe("₹1.5 Cr");
  });

  it("turns month keys into readable labels", () => {
    expect(formatMonth("2025-04")).toBe("Apr 2025");
    expect(formatMonth("2026-06")).toBe("Jun 2026");
  });
});
