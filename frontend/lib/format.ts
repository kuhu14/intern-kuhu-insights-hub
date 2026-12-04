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

/**
 * A rupee amount for a chart axis: short and without trailing zeros,
 * e.g. 4000000 -> "₹40 L", 15000000 -> "₹1.5 Cr", 50000 -> "₹50,000".
 */
export function formatRupeesAxis(amount: number): string {
  const sign = amount < 0 ? "-" : "";
  const size = Math.abs(amount);
  const trim = (value: number) => String(Number(value.toFixed(2)));
  if (size >= CRORE) return `${sign}₹${trim(size / CRORE)} Cr`;
  if (size >= LAKH) return `${sign}₹${trim(size / LAKH)} L`;
  return `${sign}₹${formatCount(size)}`;
}

const MONTH_NAMES = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

/** A YYYY-MM month key as a label, e.g. "2026-06" -> "Jun 2026". */
export function formatMonth(key: string): string {
  const [year, month] = key.split("-");
  return `${MONTH_NAMES[Number(month) - 1] ?? month} ${year}`;
}
