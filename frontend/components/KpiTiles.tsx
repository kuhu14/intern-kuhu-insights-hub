import { InfoTip } from "@/components/InfoTip";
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
  /** How the figure is worked out, behind the "i" button. */
  info: string;
};

const TILES: Tile[] = [
  {
    title: "Net sales",
    value: (kpis) => formatRupeesShort(kpis.net_sales),
    detail: (kpis) => formatRupees(kpis.net_sales),
    info:
      "The Net Value of every invoice line that matches the filters, added up. " +
      "Returns (credit notes) have negative values, so they are already taken off. " +
      "Cr = crore (1,00,00,000) and L = lakh (1,00,000); hover over the amount for the exact figure.",
  },
  {
    title: "Quantity",
    value: (kpis) => formatCount(kpis.quantity),
    detail: (kpis) => `${formatCount(kpis.quantity)} units, returns included`,
    info:
      "The units on every invoice line that matches the filters, added up. " +
      "Returned units are negative, so this is units sold minus units returned.",
  },
  {
    title: "Return %",
    value: (kpis) => formatPercent(kpis.return_pct),
    detail: (kpis) =>
      `Returns ${formatRupees(kpis.returns_value)} of gross sales ${formatRupees(kpis.gross_sales)}`,
    info:
      "Returns ÷ gross sales × 100, to 2 decimals. Returns is the value of the credit notes; " +
      "gross sales is the value of all other invoice lines, before returns are taken off. " +
      "Hover over the percentage to see both amounts.",
  },
  {
    title: "Active distributors",
    value: (kpis) => formatCount(kpis.active_distributors),
    detail: (kpis) =>
      `${formatCount(kpis.active_distributors)} distributors and ${formatCount(kpis.active_skus)} SKUs with sales`,
    info:
      "The number of different distributors with at least one invoice line (a sale or a return) " +
      "that matches the filters. A distributor is counted once, however many invoices it has.",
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
        {TILES.map((tile, index) => (
          <li
            key={tile.title}
            // relative: the hover boxes are placed against the tile.
            className="relative h-28 rounded border border-slate-200 bg-white p-4"
          >
            <div className="flex items-center justify-between gap-1">
              <p className="text-sm font-medium text-slate-700">{tile.title}</p>
              <InfoTip
                label={`How is ${tile.title} calculated?`}
                // Tiles on the left open to the right, and the other way
                // round, so the box never runs off a narrow screen.
                boxClassName={`top-full mt-1 w-64 max-w-[calc(100vw-2rem)] ${index % 2 === 0 ? "left-0" : "right-0"}`}
              >
                {tile.info}
              </InfoTip>
            </div>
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
