import {
  BRAND_SHARE_TITLE,
  BrandShareChart,
} from "@/components/charts/BrandShareChart";
import { ChartCard } from "@/components/charts/ChartCard";
import {
  MONTHLY_TREND_TITLE,
  MonthlyTrendChart,
} from "@/components/charts/MonthlyTrendChart";
import { REGION_TITLE, RegionChart } from "@/components/charts/RegionChart";
import { TOP_SKUS_TITLE, TopSkusChart } from "@/components/charts/TopSkusChart";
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
  const titles = [
    MONTHLY_TREND_TITLE,
    REGION_TITLE,
    TOP_SKUS_TITLE,
    BRAND_SHARE_TITLE,
  ];
  return (
    <div className={GRID_CLASS}>
      {titles.map((title) => (
        <ChartCard
          key={title}
          title={title}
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
