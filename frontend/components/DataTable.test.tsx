import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { SaleItem } from "@/lib/api";
import { DEFAULT_SORT, PAGE_SIZE, type SalesSort } from "@/lib/salesFilters";
import { DataTable, type TableState } from "./DataTable";

const SALE: SaleItem = {
  invoice_no: "TEST-1",
  invoice_date: "2025-04-01",
  region: "West",
  state: "Gujarat",
  dist_code: "D001",
  distributor_name: "Test Traders",
  sku_code: "EM-0001",
  sku_name: "Test Oil 100 ml",
  brand: "Test Brand",
  channel: "Chemist",
  qty: 1200,
  net_value: 1234567.5,
  is_return: false,
};

function renderTable(state: TableState, sort: SalesSort = DEFAULT_SORT) {
  const onRetry = vi.fn();
  const onClear = vi.fn();
  const onSort = vi.fn();
  render(
    <DataTable
      state={state}
      sort={sort}
      onSort={onSort}
      onRetry={onRetry}
      onClear={onClear}
    />,
  );
  return { onRetry, onClear, onSort };
}

describe("DataTable", () => {
  it("shows a sale, with the net value formatted by formatInr", () => {
    renderTable({ status: "ready", items: [SALE] });

    const cells = within(screen.getByRole("table"))
      .getAllByRole("cell")
      .map((cell) => cell.textContent);
    expect(cells).toEqual([
      "2025-04-01",
      "Test Traders",
      "Test Oil 100 ml",
      "Test Brand",
      "Chemist",
      "1,200",
      "12,34,567.50",
    ]);
  });

  it("shows a return as negative numbers", () => {
    const item = { ...SALE, qty: -10, net_value: -1127.42, is_return: true };
    renderTable({ status: "ready", items: [item] });

    expect(screen.getByRole("cell", { name: "-10" })).toBeInTheDocument();
    expect(screen.getByRole("cell", { name: "-1,127.42" })).toBeInTheDocument();
  });

  it("gives all 7 column headers a scope", () => {
    renderTable({ status: "ready", items: [SALE] });

    const headers = screen.getAllByRole("columnheader");
    expect(headers).toHaveLength(7);
    for (const header of headers) {
      expect(header).toHaveAttribute("scope", "col");
    }
  });

  it("sorts when a column header is clicked", async () => {
    const { onSort } = renderTable({ status: "ready", items: [SALE] });

    await userEvent.click(
      screen.getByRole("button", { name: "Net value (₹)" }),
    );
    expect(onSort).toHaveBeenCalledWith("net_value");
  });

  it("marks only the sorted column, with its direction", () => {
    renderTable(
      { status: "ready", items: [SALE] },
      { by: "net_value", order: "desc" },
    );

    const sorted = screen
      .getAllByRole("columnheader")
      .filter((header) => header.hasAttribute("aria-sort"));
    expect(sorted).toHaveLength(1);
    expect(sorted[0]).toHaveTextContent("Net value (₹)");
    expect(sorted[0]).toHaveAttribute("aria-sort", "descending");
  });

  it("shows skeleton rows while loading", () => {
    renderTable({ status: "loading" });

    expect(screen.getByTestId("skeleton").children).toHaveLength(PAGE_SIZE);
    expect(screen.getByRole("region")).toHaveAttribute("aria-busy", "true");
  });

  it("shows the error message and a Retry button", async () => {
    const { onRetry } = renderTable({ status: "error", message: "Oh no" });

    expect(screen.getByRole("alert")).toHaveTextContent("Oh no");
    await userEvent.click(screen.getByRole("button", { name: "Retry" }));
    expect(onRetry).toHaveBeenCalledOnce();
  });

  it("shows the empty message and a Clear filters button", async () => {
    const { onClear } = renderTable({ status: "empty" });

    expect(screen.getByText("No sales match these filters")).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "Clear filters" }),
    );
    expect(onClear).toHaveBeenCalledOnce();
  });
});
