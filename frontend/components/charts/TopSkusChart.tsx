import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Text,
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

export const TOP_SKUS_TITLE = "Which 10 SKUs have the highest net sales?";

export const TOP_SKUS_INFO =
  "Net sales (sales minus returns) added up for each SKU, which is one product in one pack size, for the filters above. Only the 10 largest are shown, largest first.";

/**
 * Width of the SKU names column. Longer names wrap onto a second line; past
 * two lines they end in "…" (the tooltip and table show the full name).
 */
const NAME_WIDTH = 170;

export type SkuBar = { sku: string; netSales: number };

/** The top 10 SKUs, highest first, named by SKU name. */
export function toSkuBars(summary: SalesSummary): SkuBar[] {
  return (summary.groups ?? []).map((group) => ({
    sku: group.label,
    netSales: group.net_value,
  }));
}

/** The table view: the 10 SKUs, highest first. */
export function toSkuTable(summary: SalesSummary): ChartTable {
  return {
    columns: ["SKU", "Net sales (₹)"],
    rows: toSkuBars(summary).map((bar) => [
      bar.sku,
      formatRupees(bar.netSales),
    ]),
  };
}

export function TopSkusChart({ filters }: { filters: DashboardFilters }) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.salesSummary(
      { ...filters, group_by: "sku", order: "desc", limit: 10 },
      signal,
    ),
  );
  return (
    <ChartCard
      title={TOP_SKUS_TITLE}
      info={TOP_SKUS_INFO}
      state={state}
      onRetry={retry}
      isEmpty={hasNoSales}
      toTable={toSkuTable}
    >
      {(summary) => <TopSkusPlot bars={toSkuBars(summary)} />}
    </ChartCard>
  );
}

function TopSkusPlot({ bars }: { bars: SkuBar[] }) {
  return (
    <ResponsiveContainer width="100%" height="100%">
      <BarChart
        data={bars}
        layout="vertical"
        margin={{ top: 20, right: 64, bottom: 0, left: 0 }}
      >
        <CartesianGrid horizontal={false} stroke={GRID_COLOR} />
        <XAxis
          type="number"
          tickFormatter={formatRupeesAxis}
          tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
          tickLine={false}
          axisLine={false}
          tickCount={4}
          height={44}
          label={{
            value: "Net sales (₹)",
            position: "insideBottom",
            fill: AXIS_TEXT_COLOR,
            fontSize: 12,
          }}
        />
        <YAxis
          type="category"
          dataKey="sku"
          width={NAME_WIDTH}
          tickLine={false}
          axisLine={{ stroke: GRID_COLOR }}
          interval={0}
          label={{
            value: "SKU",
            position: "top",
            offset: 8,
            fill: AXIS_TEXT_COLOR,
            fontSize: 12,
          }}
          tick={({ x, y, payload }) => (
            <Text
              x={Number(x) - 6}
              y={Number(y)}
              width={NAME_WIDTH - 12}
              textAnchor="end"
              verticalAnchor="middle"
              maxLines={2}
              fill={AXIS_TEXT_COLOR}
              fontSize={12}
            >
              {String(payload.value)}
            </Text>
          )}
        />
        <Tooltip
          cursor={{ fill: "#f1f5f9" }}
          formatter={(value) => [formatRupees(Number(value)), "Net sales"]}
        />
        <Bar
          dataKey="netSales"
          name="Net sales"
          fill={SERIES_COLOR}
          maxBarSize={24}
          radius={[0, 4, 4, 0]}
          isAnimationActive={false}
        >
          <LabelList
            dataKey="netSales"
            position="right"
            formatter={(value) => formatRupeesShort(Number(value))}
            fill="#0f172a"
            fontSize={12}
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
