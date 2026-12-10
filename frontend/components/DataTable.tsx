import type { ReactNode } from "react";
import type { SaleItem } from "@/lib/api";
import { PAGE_SIZE, type SalesSort, type SortField } from "@/lib/salesFilters";
import { formatInr } from "@/warmup/formatInr";

export type TableState =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "empty" }
  | { status: "ready"; items: readonly SaleItem[] };

type DataTableProps = {
  state: TableState;
  sort: SalesSort;
  /** Called with the column whose header was clicked. */
  onSort: (field: SortField) => void;
  onRetry: () => void;
  onClear: () => void;
};

const TEXT_CELL = "px-2 py-2 text-left whitespace-nowrap";
const NUMBER_CELL = "px-2 py-2 text-right whitespace-nowrap tabular-nums";

const COLUMNS: { label: string; field: SortField; className: string }[] = [
  { label: "Date", field: "invoice_date", className: TEXT_CELL },
  { label: "Distributor", field: "distributor_name", className: TEXT_CELL },
  { label: "SKU", field: "sku_name", className: TEXT_CELL },
  { label: "Brand", field: "brand", className: TEXT_CELL },
  { label: "Channel", field: "channel", className: TEXT_CELL },
  { label: "Quantity", field: "qty", className: NUMBER_CELL },
  { label: "Net value (₹)", field: "net_value", className: NUMBER_CELL },
];

/** The sales table, or a message in its place when there is nothing to show. */
export function DataTable({
  state,
  sort,
  onSort,
  onRetry,
  onClear,
}: DataTableProps) {
  if (state.status === "error") {
    return (
      <Message>
        <p role="alert">{state.message}</p>
        <MessageButton onClick={onRetry}>Retry</MessageButton>
      </Message>
    );
  }

  if (state.status === "empty") {
    return (
      <Message>
        <p>No sales match these filters</p>
        <MessageButton onClick={onClear}>Clear filters</MessageButton>
      </Message>
    );
  }

  return (
    // A wide table scrolls inside this box; tabIndex lets the keyboard do it too.
    <div
      role="region"
      aria-label="Sales table"
      aria-busy={state.status === "loading"}
      tabIndex={0}
      className="overflow-x-auto rounded border border-slate-200 bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
    >
      <table className="w-full text-sm">
        <caption className="sr-only">Sales matching the filters</caption>
        <thead className="border-b border-slate-200 bg-slate-100">
          <tr>
            {COLUMNS.map(({ label, field, className }) => {
              const order = sort.by === field ? sort.order : null;
              return (
                <th
                  key={label}
                  scope="col"
                  // Screen readers announce the sorted column and its direction.
                  aria-sort={
                    order === null
                      ? undefined
                      : order === "asc"
                        ? "ascending"
                        : "descending"
                  }
                  className={className}
                >
                  <button
                    type="button"
                    className="inline-flex items-center gap-1 rounded font-semibold hover:text-blue-800 hover:underline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
                    onClick={() => onSort(field)}
                  >
                    {label}
                    <SortIcon order={order} />
                  </button>
                </th>
              );
            })}
          </tr>
        </thead>
        {state.status === "loading" ? (
          <SkeletonRows />
        ) : (
          <tbody className="divide-y divide-slate-200">
            {state.items.map((sale) => (
              <tr key={sale.invoice_no}>
                <td className={TEXT_CELL}>{sale.invoice_date}</td>
                <td className={TEXT_CELL}>{sale.distributor_name}</td>
                <td className={TEXT_CELL}>{sale.sku_name}</td>
                <td className={TEXT_CELL}>{sale.brand}</td>
                <td className={TEXT_CELL}>{sale.channel}</td>
                <td className={NUMBER_CELL}>
                  {sale.qty.toLocaleString("en-IN")}
                </td>
                <td className={NUMBER_CELL}>{formatInr(sale.net_value)}</td>
              </tr>
            ))}
          </tbody>
        )}
      </table>
    </div>
  );
}

/** An arrow for the sorted column; a faint up-and-down arrow for the others. */
function SortIcon({ order }: { order: "asc" | "desc" | null }) {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 12 16"
      className={`h-4 w-3 shrink-0 ${order === null ? "text-slate-400" : "text-slate-900"}`}
      fill="currentColor"
    >
      {order !== "desc" && <path d="M6 2 10 7H2z" />}
      {order !== "asc" && <path d="M6 14 2 9h8z" />}
    </svg>
  );
}

/** Grey bars, one row per expected result, so the page does not jump. */
function SkeletonRows() {
  return (
    <tbody
      aria-hidden="true"
      data-testid="skeleton"
      className="animate-pulse divide-y divide-slate-200 motion-reduce:animate-none"
    >
      {Array.from({ length: PAGE_SIZE }, (_, row) => (
        <tr key={row}>
          {COLUMNS.map(({ label, className }) => (
            <td key={label} className={className}>
              <span className="inline-block h-3 w-full min-w-12 rounded bg-slate-200" />
            </td>
          ))}
        </tr>
      ))}
    </tbody>
  );
}

function Message({ children }: { children: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-4 rounded border border-slate-200 bg-white px-4 py-12 text-center">
      {children}
    </div>
  );
}

type MessageButtonProps = {
  onClick: () => void;
  children: ReactNode;
};

function MessageButton({ onClick, children }: MessageButtonProps) {
  return (
    <button
      type="button"
      className="h-10 rounded bg-blue-700 px-4 font-medium text-white hover:bg-blue-800"
      onClick={onClick}
    >
      {children}
    </button>
  );
}
