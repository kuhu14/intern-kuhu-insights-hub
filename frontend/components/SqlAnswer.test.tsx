import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { SqlAnswerData } from "@/lib/chat";
import {
  chartRows,
  columnTitle,
  formatAxis,
  formatCell,
  SqlAnswer,
} from "./SqlAnswer";

function answer(change: Partial<SqlAnswerData> = {}): SqlAnswerData {
  return {
    sql: "SELECT region, SUM(net_value) AS net_sales FROM v_sales_scoped GROUP BY 1 LIMIT 200",
    columns: ["region", "net_sales"],
    rows: [
      ["West", 12445272.73],
      ["North", 9500000.5],
    ],
    row_count: 2,
    duration_ms: 20,
    truncated: false,
    chart: { kind: "bar", x: "region", y: "net_sales" },
    ...change,
  };
}

describe("SqlAnswer", () => {
  it("says in plain English how the figures were worked out", () => {
    const explanation = [
      "Calculates net sales for each region.",
      "Only sales you are allowed to see are included.",
    ];
    render(<SqlAnswer data={answer({ explanation })} />);
    const box = screen.getByRole("region", {
      name: "How this was worked out",
    });
    expect(
      within(box)
        .getAllByRole("listitem")
        .map((li) => li.textContent),
    ).toEqual(explanation);
  });

  it("keeps the SQL one click away, closed at first", () => {
    render(<SqlAnswer data={answer()} />);
    const summary = screen.getByText("Show the query");
    const details = summary.closest("details")!;
    expect(details.open).toBe(false);
    expect(within(details).getByText(answer().sql)).toBeInTheDocument();
  });

  it("still works for a result without an explanation", () => {
    render(<SqlAnswer data={answer({ explanation: undefined })} />);
    expect(screen.getByText("How this was worked out")).toBeInTheDocument();
    expect(screen.queryByRole("listitem")).not.toBeInTheDocument();
  });

  it("shows every row in a table with readable headings", () => {
    render(<SqlAnswer data={answer()} />);
    expect(
      screen.getByRole("columnheader", { name: "Net sales" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("cell", { name: "1,24,45,272.73" }),
    ).toBeInTheDocument();
    expect(screen.getAllByRole("row")).toHaveLength(3); // heading + 2 rows
    expect(screen.getByText("2 rows in 20 ms")).toBeInTheDocument();
  });

  it("draws a chart only when the API suggests one", () => {
    const { rerender } = render(<SqlAnswer data={answer()} />);
    expect(
      screen.getByRole("figure", { name: "Chart of net sales by region" }),
    ).toBeInTheDocument();

    rerender(<SqlAnswer data={answer({ chart: null })} />);
    expect(screen.queryByRole("figure")).not.toBeInTheDocument();
  });

  it("says plainly when no rows match", () => {
    render(
      <SqlAnswer data={answer({ rows: [], row_count: 0, chart: null })} />,
    );
    expect(screen.getByText("No rows match.")).toBeInTheDocument();
    expect(screen.getByText("0 rows in 20 ms")).toBeInTheDocument();
  });

  it("says when the 200-row limit cut the result", () => {
    render(<SqlAnswer data={answer({ truncated: true, row_count: 200 })} />);
    expect(
      screen.getByText(/Only the first 200 rows are shown/),
    ).toBeInTheDocument();
  });
});

describe("formatting", () => {
  it("writes cells like the dashboard", () => {
    expect(formatCell(464383.64)).toBe("4,64,383.64");
    expect(formatCell(-188502.86)).toBe("-1,88,502.86");
    expect(formatCell(1316)).toBe("1,316");
    expect(formatCell("2026-04")).toBe("Apr 2026");
    expect(formatCell("Zandu Balm 25 ml")).toBe("Zandu Balm 25 ml");
    expect(formatCell(true)).toBe("Yes");
    expect(formatCell(null)).toBe("–");
  });

  it("turns column names into headings", () => {
    expect(columnTitle("net_sales")).toBe("Net sales");
    expect(columnTitle("region")).toBe("Region");
  });

  it("shortens axis numbers", () => {
    expect(formatAxis(15000000)).toBe("1.5 Cr");
    expect(formatAxis(4000000)).toBe("40 L");
    expect(formatAxis(50000)).toBe("50,000");
    expect(formatAxis(12.5)).toBe("12.5");
    expect(formatAxis(-200000)).toBe("-2 L");
  });
});

describe("chartRows", () => {
  const lowestFirst = answer({
    columns: ["month", "net_sales"],
    rows: [
      ["2025-07", 2630840.05],
      ["2026-09", 2700000.0],
      ["2025-04", 3100000.0],
    ],
    chart: { kind: "line", x: "month", y: "net_sales" },
  });

  it("draws a line over months in date order, whatever the query's order", () => {
    expect(chartRows(lowestFirst).map((row) => row[0])).toEqual([
      "2025-04",
      "2025-07",
      "2026-09",
    ]);
    expect(lowestFirst.rows[0][0]).toBe("2025-07"); // the table keeps it
  });

  it("keeps bars in the query's order (largest first)", () => {
    expect(chartRows(answer()).map((row) => row[0])).toEqual(["West", "North"]);
  });
});
