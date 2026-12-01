import type { SaleItem } from "@/lib/api";
import { formatInr } from "@/warmup/formatInr";

type DataTableProps = {
  items: readonly SaleItem[];
};

const TEXT_CELL = "px-2 py-2 text-left whitespace-nowrap";
const NUMBER_CELL = "px-2 py-2 text-right whitespace-nowrap tabular-nums";

const COLUMNS = [
  { label: "Date", className: TEXT_CELL },
  { label: "Distributor", className: TEXT_CELL },
  { label: "SKU", className: TEXT_CELL },
  { label: "Brand", className: TEXT_CELL },
  { label: "Channel", className: TEXT_CELL },
  { label: "Quantity", className: NUMBER_CELL },
  { label: "Net value (₹)", className: NUMBER_CELL },
];

export function DataTable({ items }: DataTableProps) {
  return (
    // A wide table scrolls inside this box; tabIndex lets the keyboard do it too.
    <div
      role="region"
      aria-label="Sales table"
      tabIndex={0}
      className="overflow-x-auto rounded border border-slate-200 bg-white focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-700"
    >
      <table className="w-full text-sm">
        <caption className="sr-only">Sales matching the filters</caption>
        <thead className="border-b border-slate-200 bg-slate-100">
          <tr>
            {COLUMNS.map(({ label, className }) => (
              <th key={label} scope="col" className={className}>
                {label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-200">
          {items.map((sale) => (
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
      </table>
    </div>
  );
}
