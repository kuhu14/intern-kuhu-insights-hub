"use client";

import { useSearchParams } from "next/navigation";
import { useMemo, type ReactNode } from "react";
import { FilterBar } from "@/components/FilterBar";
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

const TILES = ["Net sales", "Quantity", "Return %", "Active distributors"];

const CHARTS = [
  "How have net sales changed month by month?",
  "Which region has the highest net sales?",
  "Which 10 SKUs have the highest net sales?",
  "What share of net sales does each brand have?",
];

type DashboardViewProps = {
  /** Brand names for the Brand filter, loaded on the server. */
  brands: readonly string[];
};

/** Connects the URL and the shared FilterBar to every dashboard widget. */
export function DashboardView({ brands }: DashboardViewProps) {
  const search = useSearchParams().toString();
  const filters = useMemo(() => parseDashboardFilters(search), [search]);

  return (
    <DashboardLayout
      filterBar={
        <FilterBar
          filters={filters}
          brands={brands}
          showReturns={false}
          onChange={changeFilters}
          onClear={clearFilters}
        />
      }
      status={describeFilters(filters)}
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
          brands={[]}
          showReturns={false}
          onChange={doNothing}
          onClear={doNothing}
        />
      }
      status="Loading dashboard..."
    />
  );
}

type DashboardLayoutProps = {
  filterBar: ReactNode;
  status: string;
};

/**
 * The page layout. Every box has a fixed height, so nothing moves when the
 * widgets fill in.
 */
function DashboardLayout({ filterBar, status }: DashboardLayoutProps) {
  return (
    <div className="mt-4 flex flex-col gap-4">
      {filterBar}

      <p role="status" className="min-h-6 font-medium">
        {status}
      </p>

      <section aria-labelledby="kpi-heading">
        <h2 id="kpi-heading" className="sr-only">
          Key figures
        </h2>
        <ul className="grid grid-cols-2 gap-3 lg:grid-cols-4">
          {TILES.map((title) => (
            <li
              key={title}
              className="h-28 rounded border border-slate-200 bg-white p-4"
            >
              <p className="text-sm font-medium text-slate-700">{title}</p>
            </li>
          ))}
        </ul>
      </section>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {CHARTS.map((title) => (
          <section
            key={title}
            aria-label={title}
            className="h-96 rounded border border-slate-200 bg-white p-4"
          >
            <h2 className="font-semibold">{title}</h2>
          </section>
        ))}
      </div>
    </div>
  );
}
