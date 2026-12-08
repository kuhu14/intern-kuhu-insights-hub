import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceDot,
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
  GRID_COLOR,
  SERIES_COLOR,
  SURFACE_COLOR,
} from "@/lib/chartColors";
import {
  toDashboardSearch,
  type DashboardFilters,
} from "@/lib/dashboardFilters";
import {
  formatMonth,
  formatRupees,
  formatRupeesAxis,
  formatRupeesShort,
} from "@/lib/format";
import { useApiData } from "@/lib/useApiData";

export const MONTHLY_TREND_TITLE = "How have net sales changed month by month?";

export const MONTHLY_TREND_INFO =
  "Net sales (sales minus returns) added up for each calendar month of the invoice date, for the filters above. Each point is one month, and the highest month is labelled.";

export type MonthPoint = { month: string; netSales: number };

/** One point per month, oldest first (the API sorts months by key). */
export function toMonthPoints(summary: SalesSummary): MonthPoint[] {
  return (summary.groups ?? []).map((group) => ({
    month: formatMonth(group.key),
    netSales: group.net_value,
  }));
}

/** The table view: one row per month. */
export function toMonthTable(summary: SalesSummary): ChartTable {
  return {
    columns: ["Month", "Net sales (₹)"],
    rows: (summary.groups ?? []).map((group) => [
      formatMonth(group.key),
      formatRupees(group.net_value),
    ]),
  };
}

export function MonthlyTrendChart({ filters }: { filters: DashboardFilters }) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.salesSummary({ ...filters, group_by: "month" }, signal),
  );
  return (
    <ChartCard
      title={MONTHLY_TREND_TITLE}
      info={MONTHLY_TREND_INFO}
      state={state}
      onRetry={retry}
      isEmpty={hasNoSales}
      toTable={toMonthTable}
    >
      {(summary) => <MonthlyTrendPlot points={toMonthPoints(summary)} />}
    </ChartCard>
  );
}

function MonthlyTrendPlot({ points }: { points: MonthPoint[] }) {
  // Label only the highest month, so the peak is easy to find.
  const peak = points.reduce<MonthPoint | null>(
    (best, point) => (best && best.netSales >= point.netSales ? best : point),
    null,
  );
  return (
    <ResponsiveContainer width="100%" height="100%">
      <LineChart data={points} margin={{ top: 24, right: 16, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke={GRID_COLOR} />
        <XAxis
          dataKey="month"
          tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
          tickLine={false}
          axisLine={{ stroke: GRID_COLOR }}
          minTickGap={16}
          // Always show the first and last month; ticks between may be skipped.
          interval="preserveStartEnd"
          height={44}
          label={{
            value: "Month",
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
          formatter={(value) => [formatRupees(Number(value)), "Net sales"]}
        />
        <Line
          type="monotone"
          dataKey="netSales"
          name="Net sales"
          stroke={SERIES_COLOR}
          strokeWidth={2}
          dot={{
            r: 4,
            fill: SERIES_COLOR,
            stroke: SURFACE_COLOR,
            strokeWidth: 2,
          }}
          activeDot={{ r: 6, stroke: SURFACE_COLOR, strokeWidth: 2 }}
          isAnimationActive={false}
        />
        {peak && (
          <ReferenceDot
            x={peak.month}
            y={peak.netSales}
            r={0}
            label={{
              value: `Highest: ${formatRupeesShort(peak.netSales)}`,
              position: "top",
              fill: "#0f172a",
              fontSize: 12,
            }}
          />
        )}
      </LineChart>
    </ResponsiveContainer>
  );
}
