"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  AXIS_TEXT_COLOR,
  GRID_COLOR,
  SERIES_COLOR,
  SURFACE_COLOR,
} from "@/lib/chartColors";
import type { SqlAnswerData } from "@/lib/chat";
import { formatCount, formatMonth } from "@/lib/format";
import { formatInr } from "@/warmup/formatInr";

type Cell = SqlAnswerData["rows"][number][number];
type Point = { label: string; value: number };

const MONTH_KEY = /^\d{4}-\d{2}$/;
const BAR_ROW_HEIGHT = 32;

/** A column name as a heading: "net_sales" -> "Net sales". */
export function columnTitle(name: string): string {
  const words = name.replace(/_/g, " ").trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/**
 * A cell as text, the same way the dashboard writes numbers: 464383.64 ->
 * "4,64,383.64" (Indian digit grouping), 2026-04 -> "Apr 2026".
 */
export function formatCell(value: Cell): string {
  if (value === null) return "–";
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "number") {
    return Number.isInteger(value) ? formatCount(value) : formatInr(value);
  }
  return MONTH_KEY.test(value) ? formatMonth(value) : value;
}

/** A short axis label: 4000000 -> "40 L", 15000000 -> "1.5 Cr". */
export function formatAxis(value: number): string {
  const sign = value < 0 ? "-" : "";
  const size = Math.abs(value);
  const trim = (n: number) => String(Number(n.toFixed(2)));
  if (size >= 1e7) return `${sign}${trim(size / 1e7)} Cr`;
  if (size >= 1e5) return `${sign}${trim(size / 1e5)} L`;
  return size >= 1000 ? formatCount(value) : `${sign}${trim(size)}`;
}

/**
 * One query the assistant ran, shown with its answer: how it was worked out in
 * plain English (the SQL itself one click away), the rows as a table, and a
 * chart when the result is a label and a number.
 */
export function SqlAnswer({ data }: { data: SqlAnswerData }) {
  const rowWord = data.row_count === 1 ? "row" : "rows";
  const explanation = data.explanation ?? [];
  return (
    <div className="flex w-full flex-col gap-3">
      <section
        aria-label="How this was worked out"
        className="rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-800"
      >
        <h3 className="font-medium text-slate-700">How this was worked out</h3>
        {explanation.length ? (
          <ul className="mt-1 list-disc space-y-0.5 pl-5">
            {explanation.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        ) : null}
        <details className="mt-1">
          <summary className="cursor-pointer text-slate-600 hover:text-slate-900">
            Show the query
          </summary>
          <pre className="mt-1 overflow-x-auto rounded-lg border border-slate-200 bg-white px-3 py-2 whitespace-pre-wrap text-slate-800">
            <code>{data.sql}</code>
          </pre>
        </details>
      </section>

      {data.chart ? <AnswerChart data={data} /> : null}

      <div className="max-h-72 overflow-auto rounded-xl border border-slate-200">
        <table className="w-full text-left text-sm">
          <caption className="sr-only">
            Result of the query: {data.row_count} {rowWord}
          </caption>
          <thead className="sticky top-0 bg-slate-100">
            <tr>
              {data.columns.map((column, index) => (
                <th
                  key={column}
                  scope="col"
                  className={`px-3 py-2 font-medium ${typeof data.rows[0]?.[index] === "number" ? "text-right" : ""}`}
                >
                  {columnTitle(column)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.rows.map((row, rowIndex) => (
              <tr key={rowIndex} className="border-t border-slate-200">
                {row.map((cell, cellIndex) => (
                  <td
                    key={cellIndex}
                    className={`px-3 py-1.5 ${typeof cell === "number" ? "text-right tabular-nums" : ""}`}
                  >
                    {formatCell(cell)}
                  </td>
                ))}
              </tr>
            ))}
            {data.row_count === 0 ? (
              <tr>
                <td
                  colSpan={data.columns.length || 1}
                  className="px-3 py-2 text-slate-600"
                >
                  No rows match.
                </td>
              </tr>
            ) : null}
          </tbody>
        </table>
      </div>
      <p className="text-sm text-slate-600">
        {data.row_count} {rowWord} in {data.duration_ms} ms
        {data.truncated ? ". Only the first 200 rows are shown." : ""}
      </p>
    </div>
  );
}

// A month (2026-04) or a year (2025): text that sorts in date order.
const DATE_LABEL = /^\d{4}(-\d{2})?$/;

/**
 * The rows of a two-column result in the order the chart draws them. A line
 * over months or years always runs in date order, even when the query sorted
 * by value (e.g. "which month was lowest", lowest first).
 */
export function chartRows(data: SqlAnswerData): SqlAnswerData["rows"] {
  const byDate =
    data.chart?.kind === "line" &&
    data.rows.every((row) => DATE_LABEL.test(String(row[0])));
  return byDate
    ? [...data.rows].sort((a, b) => String(a[0]).localeCompare(String(b[0])))
    : data.rows;
}

function AnswerChart({ data }: { data: SqlAnswerData }) {
  const chart = data.chart!;
  const points: Point[] = chartRows(data).map((row) => ({
    label: formatCell(row[0]),
    value: Number(row[1]),
  }));
  const valueName = columnTitle(chart.y);
  const tooltip = (
    <Tooltip
      formatter={(value) => [formatCell(Number(value)), valueName]}
      cursor={{ fill: GRID_COLOR }}
    />
  );
  const axisText = { fill: AXIS_TEXT_COLOR, fontSize: 12 };
  const height =
    chart.kind === "bar"
      ? Math.max(160, points.length * BAR_ROW_HEIGHT + 40)
      : 256;

  return (
    <figure
      aria-label={`Chart of ${valueName.toLowerCase()} by ${columnTitle(chart.x).toLowerCase()}`}
      className="w-full rounded-xl border border-slate-200 p-3"
      style={{ height }}
    >
      <ResponsiveContainer width="100%" height="100%">
        {chart.kind === "line" ? (
          <LineChart data={points} margin={{ top: 8, right: 16, bottom: 0 }}>
            <CartesianGrid vertical={false} stroke={GRID_COLOR} />
            <XAxis
              dataKey="label"
              tick={axisText}
              tickLine={false}
              axisLine={{ stroke: GRID_COLOR }}
              interval="preserveStartEnd"
              minTickGap={16}
            />
            <YAxis
              tickFormatter={formatAxis}
              tick={axisText}
              tickLine={false}
              axisLine={false}
              width={64}
            />
            {tooltip}
            <Line
              type="monotone"
              dataKey="value"
              name={valueName}
              stroke={SERIES_COLOR}
              strokeWidth={2}
              dot={{
                r: 4,
                fill: SERIES_COLOR,
                stroke: SURFACE_COLOR,
                strokeWidth: 2,
              }}
              activeDot={{ r: 6, stroke: SURFACE_COLOR, strokeWidth: 2 }}
              isAnimationActive={false}
            />
          </LineChart>
        ) : (
          // Horizontal bars, so long names such as product names stay readable.
          <BarChart
            data={points}
            layout="vertical"
            margin={{ top: 0, right: 16, bottom: 0 }}
          >
            <CartesianGrid horizontal={false} stroke={GRID_COLOR} />
            <XAxis
              type="number"
              tickFormatter={formatAxis}
              tick={axisText}
              tickLine={false}
              axisLine={false}
            />
            <YAxis
              type="category"
              dataKey="label"
              tick={axisText}
              tickLine={false}
              axisLine={{ stroke: GRID_COLOR }}
              width={150}
            />
            {tooltip}
            <Bar
              dataKey="value"
              name={valueName}
              fill={SERIES_COLOR}
              radius={[0, 4, 4, 0]}
              maxBarSize={20}
              isAnimationActive={false}
            />
          </BarChart>
        )}
      </ResponsiveContainer>
    </figure>
  );
}
