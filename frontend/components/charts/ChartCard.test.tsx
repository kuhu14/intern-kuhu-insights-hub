import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { SalesSummary } from "@/lib/api";
import { toRegionTable } from "./RegionChart";
import { ChartCard, hasNoSales } from "./ChartCard";

const TITLE = "Which region has the highest net sales?";
const INFO = "Net sales added up for each region.";

const REGIONS: SalesSummary = {
  net_value: 30705937.5,
  quantity: 0,
  row_count: 2726,
  groups: [
    {
      key: "West",
      label: "West",
      net_value: 18726486.86,
      quantity: 0,
      row_count: 1359,
    },
    {
      key: "East",
      label: "East",
      net_value: 11979450.64,
      quantity: 0,
      row_count: 1367,
    },
  ],
};

const NO_SALES: SalesSummary = {
  net_value: 0,
  quantity: 0,
  row_count: 0,
  groups: [],
};

function renderCard(data: SalesSummary) {
  render(
    <ChartCard
      title={TITLE}
      info={INFO}
      state={{ status: "ready", data }}
      onRetry={vi.fn()}
      isEmpty={hasNoSales}
      toTable={toRegionTable}
    >
      {() => <p>the chart</p>}
    </ChartCard>,
  );
}

describe("ChartCard", () => {
  it("has the question as its title", () => {
    renderCard(REGIONS);
    expect(screen.getByRole("heading", { name: TITLE })).toBeInTheDocument();
    expect(screen.getByRole("region", { name: TITLE })).toBeInTheDocument();
  });

  it("explains the numbers behind an i button next to the title", async () => {
    renderCard(REGIONS);
    const info = screen.getByRole("button", {
      name: `How it is calculated: ${TITLE}`,
    });
    // Not part of the title, so the chart's name stays the question.
    expect(screen.getByRole("heading", { name: TITLE })).toBeInTheDocument();
    expect(info).toHaveAccessibleDescription(INFO);

    await userEvent.click(info);
    expect(screen.getByRole("tooltip")).toHaveTextContent(INFO);
  });

  it("switches between the chart and a table of the same data", async () => {
    renderCard(REGIONS);
    expect(screen.getByText("the chart")).toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: "View as table" }),
    );

    const table = screen.getByRole("table", { name: TITLE });
    const rows = within(table).getAllByRole("row");
    expect(rows.map((row) => row.textContent)).toEqual([
      "RegionNet sales (₹)",
      "West₹1,87,26,486.86",
      "East₹1,19,79,450.64",
    ]);
    expect(screen.queryByText("the chart")).not.toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("button", { name: "View as chart" }),
    );
    expect(screen.getByText("the chart")).toBeInTheDocument();
  });

  it("shows an empty state, with no chart and no table toggle", () => {
    renderCard(NO_SALES);
    expect(
      screen.getByText("No sales match these filters"),
    ).toBeInTheDocument();
    expect(screen.queryByText("the chart")).not.toBeInTheDocument();
    // The button keeps its space but is hidden from everyone: screen
    // readers do not see it, and it cannot be focused or clicked.
    expect(
      screen.queryByRole("button", { name: "View as table" }),
    ).not.toBeInTheDocument();
    const hidden = screen.getByText("View as table", { selector: "button" });
    expect(hidden).toBeDisabled();
    expect(hidden).toHaveAttribute("aria-hidden", "true");
  });

  it("shows a skeleton while loading and Retry after an error", async () => {
    const onRetry = vi.fn();
    const props = {
      title: TITLE,
      info: INFO,
      onRetry,
      isEmpty: hasNoSales,
      toTable: toRegionTable,
    };
    const { rerender } = render(
      <ChartCard<SalesSummary> {...props} state={{ status: "loading" }}>
        {() => null}
      </ChartCard>,
    );
    expect(screen.getByTestId("chart-skeleton")).toBeInTheDocument();

    rerender(
      <ChartCard<SalesSummary>
        {...props}
        state={{ status: "error", message: "We could not load this data." }}
      >
        {() => null}
      </ChartCard>,
    );
    await userEvent.click(
      screen.getByRole("button", { name: `Retry: ${TITLE}` }),
    );
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
