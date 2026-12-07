import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  type LabelProps,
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
import { AXIS_TEXT_COLOR, GRID_COLOR, SERIES_COLOR } from "@/lib/chartColors";
import {
  toDashboardSearch,
  type DashboardFilters,
} from "@/lib/dashboardFilters";
import {
  formatRupees,
  formatRupeesAxis,
  formatRupeesShort,
} from "@/lib/format";
import { useApiData } from "@/lib/useApiData";

export const REGION_TITLE = "Which region has the highest net sales?";

export const REGION_INFO =
  "Net sales (sales minus returns) added up for each region, for the filters above, and shown largest first.";

export type RegionBar = { region: string; netSales: number };

/** One bar per region, highest first (the API sorts with order=desc). */
export function toRegionBars(summary: SalesSummary): RegionBar[] {
  return (summary.groups ?? []).map((group) => ({
    region: group.label,
    netSales: group.net_value,
  }));
}

/** The table view: one row per region, highest first. */
export function toRegionTable(summary: SalesSummary): ChartTable {
  return {
    columns: ["Region", "Net sales (₹)"],
    rows: toRegionBars(summary).map((bar) => [
      bar.region,
      formatRupees(bar.netSales),
    ]),
  };
}

export function RegionChart({ filters }: { filters: DashboardFilters }) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.salesSummary({ ...filters, group_by: "region", order: "desc" }, signal),
  );
  return (
    <ChartCard
      title={REGION_TITLE}
      info={REGION_INFO}
      state={state}
      onRetry={retry}
      isEmpty={hasNoSales}
      toTable={toRegionTable}
    >
      {(summary) => <RegionPlot bars={toRegionBars(summary)} />}
    </ChartCard>
  );
}

function RegionPlot({ bars }: { bars: RegionBar[] }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={bars} margin={{ top: 24, right: 16, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={GRID_COLOR} />
        <XAxis
          dataKey="region"
          tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: GRID_COLOR }}
          height={44}
          label={{
            value: "Region",
            position: "insideBottom",
            fill: AXIS_TEXT_COLOR,
            fontSize: 12,
          }}
        />
        <YAxis
          tickFormatter={formatRupeesAxis}
          tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
          tickLine={false}
          axisLine={false}
          width={80}
          label={{
            value: "Net sales (₹)",
            angle: -90,
            position: "insideLeft",
            style: { textAnchor: "middle" },
            fill: AXIS_TEXT_COLOR,
            fontSize: 12,
          }}
        />
        <Tooltip
          cursor={{ fill: "#f1f5f9" }}
          formatter={(value) => [formatRupees(Number(value)), "Net sales"]}
        />
        <Bar
          dataKey="netSales"
          name="Net sales"
          fill={SERIES_COLOR}
          maxBarSize={48}
          radius={[4, 4, 0, 0]}
          isAnimationActive={false}
        >
          <LabelList dataKey="netSales" content={ColumnValueLabel} />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}

/**
 * The value above a column, on one line. (Recharts' own label would wrap
 * the text to the column's width, e.g. "₹1.87" over "Cr".)
 */
function ColumnValueLabel({ x, y, width, value }: LabelProps) {
  return (
    <text
      x={Number(x) + Number(width) / 2}
      y={Number(y) - 6}
      textAnchor="middle"
      fill="#0f172a"
      fontSize={12}
    >
      {formatRupeesShort(Number(value))}
    </text>
  );
}
