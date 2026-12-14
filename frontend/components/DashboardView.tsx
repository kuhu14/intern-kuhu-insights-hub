"use client";

import { useSearchParams } from "next/navigation";
import { useMemo, type ReactNode } from "react";
import {
  DashboardCharts,
  DashboardChartsFallback,
} from "@/components/charts/DashboardCharts";
import { FilterBar } from "@/components/FilterBar";
import { KpiTileGrid, KpiTiles } from "@/components/KpiTiles";
import {
  describeFilters,
  parseDashboardFilters,
  toDashboardSearch,
  type DashboardFilters,
} from "@/lib/dashboardFilters";

/** Put the filters in the URL. Next.js then re-renders useSearchParams. */
function pushFilters(filters: DashboardFilters) {
  const search = toDashboardSearch(filters);
  const url = search ? `/dashboard?${search}` : "/dashboard";
  if (url !== window.location.pathname + window.location.search) {
    window.history.pushState(null, "", url);
  }
}

// Reads the URL at the moment of the change, so two quick changes
// (for example both dates) never overwrite each other.
function changeFilters(changes: DashboardFilters) {
  pushFilters({ ...parseDashboardFilters(window.location.search), ...changes });
}

function clearFilters() {
  pushFilters({});
}

type DashboardViewProps = {
  /** The user's regions for the Region filter, loaded on the server. */
  regions: readonly string[];
  /** The user's brands for the Brand filter, loaded on the server. */
  brands: readonly string[];
};

/** Connects the URL and the shared FilterBar to every dashboard widget. */
export function DashboardView({ regions, brands }: DashboardViewProps) {
  const search = useSearchParams().toString();
  const filters = useMemo(() => parseDashboardFilters(search), [search]);

  return (
    <DashboardLayout
      filterBar={
        <FilterBar
          filters={filters}
          regions={regions}
          brands={brands}
          showReturns={false}
          onChange={changeFilters}
          onClear={clearFilters}
        />
      }
      status={describeFilters(filters)}
      tiles={<KpiTiles filters={filters} />}
      charts={<DashboardCharts filters={filters} brands={brands} />}
    />
  );
}

function doNothing() {}

/** Shown for a moment until the server and browser have the brands and URL. */
export function DashboardViewFallback() {
  return (
    <DashboardLayout
      filterBar={
        <FilterBar
          filters={{}}
          regions={[]}
          brands={[]}
          showReturns={false}
          onChange={doNothing}
          onClear={doNothing}
        />
      }
      status="Loading dashboard..."
      tiles={<KpiTileGrid state={{ status: "loading" }} onRetry={doNothing} />}
      charts={<DashboardChartsFallback />}
    />
  );
}

type DashboardLayoutProps = {
  filterBar: ReactNode;
  status: string;
  tiles: ReactNode;
  charts: ReactNode;
};

/**
 * The page layout. Every box has a fixed height, so nothing moves when the
 * widgets fill in.
 */
function DashboardLayout({
  filterBar,
  status,
  tiles,
  charts,
}: DashboardLayoutProps) {
  return (
    <div className="mt-4 flex flex-col gap-4">
      {filterBar}

      <p role="status" className="min-h-6 font-medium">
        {status}
      </p>

      {tiles}

      {charts}
    </div>
  );
}
