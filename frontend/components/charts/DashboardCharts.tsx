import {
  BRAND_SHARE_INFO,
  BRAND_SHARE_TITLE,
  BrandShareChart,
} from "@/components/charts/BrandShareChart";
import { ChartCard } from "@/components/charts/ChartCard";
import {
  MONTHLY_TREND_INFO,
  MONTHLY_TREND_TITLE,
  MonthlyTrendChart,
} from "@/components/charts/MonthlyTrendChart";
import {
  REGION_INFO,
  REGION_TITLE,
  RegionChart,
} from "@/components/charts/RegionChart";
import {
  TOP_SKUS_INFO,
  TOP_SKUS_TITLE,
  TopSkusChart,
} from "@/components/charts/TopSkusChart";
import type { DashboardFilters } from "@/lib/dashboardFilters";

const GRID_CLASS = "grid grid-cols-1 gap-4 xl:grid-cols-2";

type DashboardChartsProps = {
  filters: DashboardFilters;
  brands: readonly string[];
};

/** The four charts. Each loads its own data, so the requests run in parallel. */
export function DashboardCharts({ filters, brands }: DashboardChartsProps) {
  return (
    <div className={GRID_CLASS}>
      <MonthlyTrendChart filters={filters} />
      <RegionChart filters={filters} />
      <TopSkusChart filters={filters} />
      <BrandShareChart filters={filters} brands={brands} />
    </div>
  );
}

function doNothing() {}

/** The same four cards as skeletons, before the URL has been read. */
export function DashboardChartsFallback() {
  // The same titles and "i" buttons as the loaded cards, so nothing moves.
  const cards = [
    [MONTHLY_TREND_TITLE, MONTHLY_TREND_INFO],
    [REGION_TITLE, REGION_INFO],
    [TOP_SKUS_TITLE, TOP_SKUS_INFO],
    [BRAND_SHARE_TITLE, BRAND_SHARE_INFO],
  ];
  return (
    <div className={GRID_CLASS}>
      {cards.map(([title, info]) => (
        <ChartCard
          key={title}
          title={title}
          info={info}
          state={{ status: "loading" }}
          onRetry={doNothing}
          isEmpty={() => true}
          toTable={() => ({ columns: [], rows: [] })}
        >
          {() => null}
        </ChartCard>
      ))}
    </div>
  );
}
