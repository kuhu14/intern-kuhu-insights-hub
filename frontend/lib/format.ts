import { formatInr } from "@/warmup/formatInr";

const CRORE = 1_00_00_000;
const LAKH = 1_00_000;

/** The exact amount in rupees, e.g. "₹6,09,84,552.24". */
export function formatRupees(amount: number): string {
  const sign = amount < 0 ? "-" : "";
  return `${sign}₹${formatInr(Math.abs(amount))}`;
}

/**
 * A short amount for a tile: crore or lakh with 2 decimals, otherwise the
 * full amount. The unit is chosen from the exact amount, so 99,99,999.99 is
 * "₹100.00 L" (still below 1 crore), e.g. 60984552.24 -> "₹6.10 Cr".
 */
export function formatRupeesShort(amount: number): string {
  const sign = amount < 0 ? "-" : "";
  const size = Math.abs(amount);
  if (size >= CRORE) return `${sign}₹${(size / CRORE).toFixed(2)} Cr`;
  if (size >= LAKH) return `${sign}₹${(size / LAKH).toFixed(2)} L`;
  return formatRupees(amount);
}

/** A whole number with Indian grouping, e.g. 568254 -> "5,68,254". */
export function formatCount(value: number): string {
  return Math.round(value).toLocaleString("en-IN");
}

/** A percentage with 2 decimals, e.g. 0.31 -> "0.31%". */
export function formatPercent(value: number): string {
  return `${value.toFixed(2)}%`;
}
