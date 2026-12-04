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
import { ChartCard } from "@/components/charts/ChartCard";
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

/** Width of the SKU names column; longer names wrap onto a second line. */
const NAME_WIDTH = 150;

export type SkuBar = { sku: string; netSales: number };

/** The top 10 SKUs, highest first, named by SKU name. */
export function toSkuBars(summary: SalesSummary): SkuBar[] {
  return (summary.groups ?? []).map((group) => ({
    sku: group.label,
    netSales: group.net_value,
  }));
}

export function TopSkusChart({ filters }: { filters: DashboardFilters }) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.salesSummary(
      { ...filters, group_by: "sku", order: "desc", limit: 10 },
      signal,
    ),
  );
  return (
    <ChartCard title={TOP_SKUS_TITLE} state={state} onRetry={retry}>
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
        margin={{ top: 0, right: 64, bottom: 0, left: 0 }}
      >
        <CartesianGrid horizontal={false} stroke={GRID_COLOR} />
        <XAxis
          type="number"
          tickFormatter={formatRupeesAxis}
          tick={{ fill: AXIS_TEXT_COLOR, fontSize: 12 }}
          tickLine={false}
          axisLine={false}
          tickCount={4}
        />
        <YAxis
          type="category"
          dataKey="sku"
          width={NAME_WIDTH}
          tickLine={false}
          axisLine={{ stroke: GRID_COLOR }}
          interval={0}
          tick={({ x, y, payload }) => (
            <Text
              x={Number(x) - 6}
              y={Number(y)}
              width={NAME_WIDTH - 12}
              textAnchor="end"
              verticalAnchor="middle"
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
