import { useId, useState, type ReactNode } from "react";
import { InfoTip } from "@/components/InfoTip";
import type { SalesSummary } from "@/lib/api";
import type { ApiState } from "@/lib/useApiData";

/** The same numbers as the chart, as rows of text for the table view. */
export type ChartTable = {
  columns: string[];
  rows: string[][];
};

type ChartCardProps<T> = {
  /** The question the chart answers. */
  title: string;
  /** How the chart's numbers are worked out, behind the "i" button. */
  info: string;
  state: ApiState<T>;
  onRetry: () => void;
  /** True when the filters match no sales. */
  isEmpty: (data: T) => boolean;
  /** The data as a table, for "View as table". */
  toTable: (data: T) => ChartTable;
  /** Draws the chart once the data has loaded. */
  children: (data: T) => ReactNode;
};

/** For the charts built on /sales/summary: no matching rows. */
export function hasNoSales(summary: SalesSummary): boolean {
  return summary.row_count === 0;
}

/**
 * The frame every chart shares: a title, a "View as table" toggle, and then
 * a skeleton, an error with Retry, an empty message, the chart or its table.
 * The card has a fixed height, so the page never jumps.
 */
export function ChartCard<T>({
  title,
  info,
  state,
  onRetry,
  isEmpty,
  toTable,
  children,
}: ChartCardProps<T>) {
  const headingId = useId();
  const [showTable, setShowTable] = useState(false);
  const data =
    state.status === "ready" && !isEmpty(state.data) ? state.data : null;

  return (
    <section
      aria-labelledby={headingId}
      aria-busy={state.status === "loading"}
      className="flex h-[26rem] min-w-0 flex-col rounded border border-slate-200 bg-white p-4"
    >
      {/* relative: the "i" box opens across the full width of the card. */}
      <div className="relative flex items-start justify-between gap-3">
        <div className="flex items-start gap-1">
          <h2 id={headingId} className="font-semibold">
            {title}
          </h2>
          <InfoTip
            label={`How it is calculated: ${title}`}
            boxClassName="inset-x-0 top-full mt-2"
          >
            {info}
          </InfoTip>
        </div>
        {/* The button always takes its space, so the title wraps the same
            way and the chart does not move when the data arrives. Until
            there is data it is invisible, disabled and hidden from screen
            readers (without relying on the CSS alone). */}
        <button
          type="button"
          disabled={data === null}
          aria-hidden={data === null}
          className={`h-8 shrink-0 rounded border border-slate-500 bg-white px-3 text-sm font-medium hover:bg-slate-100 ${data === null ? "invisible" : ""}`}
          onClick={() => setShowTable(!showTable)}
        >
          {showTable ? "View as chart" : "View as table"}
        </button>
      </div>

      <div className="mt-3 min-h-0 flex-1">
        {state.status === "loading" && (
          <div
            aria-hidden="true"
            data-testid="chart-skeleton"
            className="h-full w-full animate-pulse rounded bg-slate-100 motion-reduce:animate-none"
          />
        )}

        {state.status === "error" && (
          <div className="flex h-full flex-col items-start justify-center gap-3">
            <p role="alert" className="text-red-700">
              {state.message}
            </p>
            <button
              type="button"
              aria-label={`Retry: ${title}`}
              className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100"
              onClick={onRetry}
            >
              Retry
            </button>
          </div>
        )}

        {state.status === "ready" && data === null && (
          <div className="flex h-full flex-col items-center justify-center gap-1 text-center">
            <p className="font-medium">No sales match these filters</p>
            <p className="text-sm text-slate-600">
              Try a wider date range or clear a filter.
            </p>
          </div>
        )}

        {data !== null &&
          (showTable ? (
            <DataTableView title={title} table={toTable(data)} />
          ) : (
            children(data)
          ))}
      </div>
    </section>
  );
}

function DataTableView({ title, table }: { title: string; table: ChartTable }) {
  return (
    // Focusable, so keyboard users can scroll a long table.
    <div
      role="region"
      aria-label={`${title} (table)`}
      tabIndex={0}
      className="h-full overflow-auto"
    >
      <table className="w-full text-sm">
        <caption className="sr-only">{title}</caption>
        <thead className="sticky top-0 bg-white">
          <tr className="border-b border-slate-300">
            {table.columns.map((column, index) => (
              <th
                key={column}
                scope="col"
                className={`px-2 py-1 font-semibold ${index === 0 ? "text-left" : "text-right"}`}
              >
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {table.rows.map((row) => (
            <tr key={row[0]} className="border-b border-slate-100">
              {row.map((cell, index) => (
                <td
                  key={table.columns[index]}
                  className={`px-2 py-1 ${index === 0 ? "text-left" : "text-right tabular-nums"}`}
                >
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
