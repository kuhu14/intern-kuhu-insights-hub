import { api, type Kpis } from "@/lib/api";
import {
  toDashboardSearch,
  type DashboardFilters,
} from "@/lib/dashboardFilters";
import {
  formatCount,
  formatPercent,
  formatRupees,
  formatRupeesShort,
} from "@/lib/format";
import { useApiData, type ApiState } from "@/lib/useApiData";

type Tile = {
  title: string;
  /** What the tile shows. */
  value: (kpis: Kpis) => string;
  /** The exact figure, shown on hover and keyboard focus. */
  detail: (kpis: Kpis) => string;
};

const TILES: Tile[] = [
  {
    title: "Net sales",
    value: (kpis) => formatRupeesShort(kpis.net_sales),
    detail: (kpis) => formatRupees(kpis.net_sales),
  },
  {
    title: "Quantity",
    value: (kpis) => formatCount(kpis.quantity),
    detail: (kpis) => `${formatCount(kpis.quantity)} units, returns included`,
  },
  {
    title: "Return %",
    value: (kpis) => formatPercent(kpis.return_pct),
    detail: (kpis) =>
      `Returns ${formatRupees(kpis.returns_value)} of gross sales ${formatRupees(kpis.gross_sales)}`,
  },
  {
    title: "Active distributors",
    value: (kpis) => formatCount(kpis.active_distributors),
    detail: (kpis) =>
      `${formatCount(kpis.active_distributors)} distributors and ${formatCount(kpis.active_skus)} SKUs with sales`,
  },
];

/** Loads /kpis for the filters and shows the four tiles. */
export function KpiTiles({ filters }: { filters: DashboardFilters }) {
  const { state, retry } = useApiData(toDashboardSearch(filters), (signal) =>
    api.kpis(filters, signal),
  );
  return <KpiTileGrid state={state} onRetry={retry} />;
}

type KpiTileGridProps = {
  state: ApiState<Kpis>;
  onRetry: () => void;
};

export function KpiTileGrid({ state, onRetry }: KpiTileGridProps) {
  return (
    <section
      aria-labelledby="kpi-heading"
      aria-busy={state.status === "loading"}
    >
      <h2 id="kpi-heading" className="sr-only">
        Key figures
      </h2>

      {state.status === "error" && (
        <div className="mb-3 flex flex-wrap items-center gap-3">
          <p role="alert" className="text-red-700">
            {state.message}
          </p>
          <button
            type="button"
            className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100"
            onClick={onRetry}
          >
            Retry key figures
          </button>
        </div>
      )}

      <ul className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {TILES.map((tile) => (
          <li
            key={tile.title}
            // relative: the hover box is placed inside the tile's width.
            className="relative h-28 rounded border border-slate-200 bg-white p-4"
          >
            <p className="text-sm font-medium text-slate-700">{tile.title}</p>
            <TileValue tile={tile} state={state} />
          </li>
        ))}
      </ul>
    </section>
  );
}

function TileValue({ tile, state }: { tile: Tile; state: ApiState<Kpis> }) {
  if (state.status === "loading") {
    return (
      <div
        aria-hidden="true"
        data-testid="tile-skeleton"
        className="mt-3 h-8 w-24 animate-pulse rounded bg-slate-200 motion-reduce:animate-none"
      />
    );
  }
  if (state.status === "error") {
    return (
      <p className="mt-2 text-2xl font-semibold text-slate-400">
        <span aria-hidden="true">—</span>
        <span className="sr-only">Not available</span>
      </p>
    );
  }

  const value = tile.value(state.data);
  const detail = tile.detail(state.data);
  return (
    // Focusable, so keyboard users can open the exact figure too.
    <p tabIndex={0} className="group mt-2 inline-block text-2xl font-semibold">
      <span aria-hidden="true">{value}</span>
      <span className="sr-only">{`${value}. ${detail}`}</span>
      <span
        aria-hidden="true"
        className="absolute inset-x-2 top-full z-10 -mt-2 hidden rounded bg-slate-900 px-2 py-1 text-sm font-normal text-white group-hover:block group-focus:block"
      >
        {detail}
      </span>
    </p>
  );
}
