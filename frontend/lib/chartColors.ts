/**
 * Chart colours. The 8 brand colours are a colour-blind-safe set, checked
 * for red-green and blue-yellow colour blindness in this order: neighbours
 * in the list stay easy to tell apart.
 */

/** Colour for charts with a single series (trend, region, top SKUs). */
export const SERIES_COLOR = "#2a78d6";

export const BRAND_PALETTE = [
  "#2a78d6", // blue
  "#eb6834", // orange
  "#1baf7a", // aqua
  "#eda100", // yellow
  "#e87ba4", // magenta
  "#008300", // green
  "#6250d6", // violet
  "#e34948", // red
] as const;

/** Axis text, grid lines and the gap between touching marks. */
export const AXIS_TEXT_COLOR = "#475569";
export const GRID_COLOR = "#e2e8f0";
export const SURFACE_COLOR = "#ffffff";

/**
 * A brand's place in the palette. A brand keeps the same colour whatever the
 * filters: it comes from the brand's place in the full brand list, not from
 * its rank in the chart.
 */
export function brandSlot(brand: string, allBrands: readonly string[]): number {
  const index = allBrands.indexOf(brand);
  return (index === -1 ? 0 : index) % BRAND_PALETTE.length;
}
