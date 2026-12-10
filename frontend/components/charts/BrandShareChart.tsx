import {
  Bar,
  BarChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  ChartCard,
  hasNoSales,
  type ChartTable,
} from "@/components/charts/ChartCard";
import { api, type SalesSummary } from "@/lib/api";
import {
  AXIS_TEXT_COLOR,
  BRAND_PALETTE,
  brandSlot,
  GRID_COLOR,
  SURFACE_COLOR,
} from "@/lib/chartColors";
import {
  toDashboardSearch,
  type DashboardFilters,
} from "@/lib/dashboardFilters";
import { formatRupees, formatRupeesShort } from "@/lib/format";
import { useApiData } from "@/lib/useApiData";

export const BRAND_SHARE_TITLE =
  "What share of net sales does each brand have?";

export const BRAND_SHARE_INFO =
  "Each brand's net sales ÷ the net sales of all brands × 100, for the filters above. The bar always adds up to 100%; the list gives each brand's share and amount, largest first.";

export type BrandShare = {
  brand: string;
  netSales: number;
  /** Percent of the total net sales, 0 to 100. */
  share: number;
  /** Place in BRAND_PALETTE; fixed per brand. */
  slot: number;
  color: string;
};

/** Each brand's share of the total, largest first (order=desc). */
export function toBrandShares(
  summary: SalesSummary,
  allBrands: readonly string[],
): BrandShare[] {
  const total = summary.net_value;
  // Without the server's list, colour the brands in the order they appear.
  const colorOrder =
    allBrands.length > 0
      ? allBrands
      : (summary.groups ?? []).map((group) => group.key).sort();
  return (summary.groups ?? []).map((group) => {
    const slot = brandSlot(group.key, colorOrder);
    return {
      brand: group.label,
      netSales: group.net_value,
      share: total > 0 ? (group.net_value / total) * 100 : 0,
      slot,
      color: BRAND_PALETTE[slot],
    };
  });
}

/** The table view: one row per brand, largest share first. */
export function toBrandTable(summary: SalesSummary): ChartTable {
  return {
    columns: ["Brand", "Share", "Net sales (₹)"],
    rows: toBrandShares(summary, []).map((share) => [
      share.brand,
      `${share.share.toFixed(2)}%`,
      formatRupees(share.netSales),
    ]),
  };
}

type BrandShareChartProps = {
  filters: DashboardFilters;
  /** The full brand list, so each brand keeps its colour under any filter. */
  brands: readonly string[];
};

export function BrandShareChart({ filters, brands }: BrandShareChartProps) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.salesSummary({ ...filters, group_by: "brand", order: "desc" }, signal),
  );
  return (
    <ChartCard
      title={BRAND_SHARE_TITLE}
      info={BRAND_SHARE_INFO}
      state={state}
      onRetry={retry}
      isEmpty={hasNoSales}
      toTable={toBrandTable}
    >
      {(summary) => <BrandSharePlot shares={toBrandShares(summary, brands)} />}
    </ChartCard>
  );
}

function BrandSharePlot({ shares }: { shares: BrandShare[] }) {
  // The bar is one 100% stack. Its segments follow the fixed colour order,
  // so neighbouring colours are always a checked, easy-to-separate pair.
  const segments = [...shares].sort((a, b) => a.slot - b.slot);
  const row = Object.fromEntries(shares.map((s) => [s.brand, s.share]));

  return (
    <div className="flex h-full flex-col gap-3">
      <div className="h-20 shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={[row]}
            layout="vertical"
            margin={{ top: 0, right: 16, bottom: 0, left: 16 }}
          >
            <XAxis
              type="number"
              domain={[0, 100]}
              ticks={[0, 25, 50, 75, 100]}
              tickFormatter={(value) => `${value}%`}
              tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: GRID_COLOR }}
              height={44}
              label={{
                value: "Share of net sales (%)",
                position: "insideBottom",
                fill: AXIS_TEXT_COLOR,
                fontSize: 12,
              }}
            />
            <YAxis type="category" hide />
            <Tooltip
              cursor={false}
              formatter={(value, name) => [
                `${Number(value).toFixed(2)}%`,
                String(name),
              ]}
            />
            {segments.map((segment) => (
              <Bar
                key={segment.brand}
                dataKey={segment.brand}
                stackId="share"
                fill={segment.color}
                // A thin surface-coloured line keeps touching colours apart.
                stroke={SURFACE_COLOR}
                strokeWidth={2}
                barSize={24}
                isAnimationActive={false}
              />
            ))}
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* The list names every brand, so colour is never the only clue. */}
      <ol className="min-h-0 flex-1 overflow-y-auto text-sm">
        {shares.map((share) => (
          <li
            key={share.brand}
            className="flex items-center gap-2 border-b border-slate-100 py-0.5 last:border-0"
          >
            <span
              aria-hidden="true"
              className="size-3 shrink-0 rounded-sm"
              style={{ backgroundColor: share.color }}
            />
            <span className="min-w-0 flex-1 truncate">{share.brand}</span>
            <span className="font-semibold tabular-nums">
              {share.share.toFixed(1)}%
            </span>
            <span
              className="w-20 text-right text-slate-600 tabular-nums"
              title={formatRupees(share.netSales)}
            >
              {formatRupeesShort(share.netSales)}
            </span>
          </li>
        ))}
      </ol>
    </div>
  );
}
