import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Kpis } from "@/lib/api";
import { KpiTileGrid } from "./KpiTiles";

// /kpis with no filters (answer key case K01).
const ALL_DATA: Kpis = {
  net_sales: 60984552.24,
  quantity: 568254,
  gross_sales: 61173055.1,
  returns_value: 188502.86,
  return_pct: 0.31,
  active_distributors: 24,
  active_skus: 23,
};

/** The value shown on the tile with this title. */
function tile(title: string) {
  const item = screen.getByText(title).closest("li");
  if (!item) throw new Error(`No tile called ${title}`);
  return within(item);
}

describe("KPI tiles", () => {
  it("shows each value in Indian format with the short form for rupees", () => {
    render(
      <KpiTileGrid
        state={{ status: "ready", data: ALL_DATA }}
        onRetry={vi.fn()}
      />,
    );

    expect(tile("Net sales").getByText("₹6.10 Cr")).toBeInTheDocument();
    expect(tile("Quantity").getByText("5,68,254")).toBeInTheDocument();
    expect(tile("Return %").getByText("0.31%")).toBeInTheDocument();
    expect(tile("Active distributors").getByText("24")).toBeInTheDocument();
  });

  it("has the exact value for hover and for screen readers", () => {
    render(
      <KpiTileGrid
        state={{ status: "ready", data: ALL_DATA }}
        onRetry={vi.fn()}
      />,
    );

    // The hover box, and the text a screen reader reads.
    expect(tile("Net sales").getByText("₹6,09,84,552.24")).toBeInTheDocument();
    expect(
      tile("Net sales").getByText("₹6.10 Cr. ₹6,09,84,552.24"),
    ).toBeInTheDocument();
    expect(
      tile("Return %").getByText(
        "Returns ₹1,88,502.86 of gross sales ₹6,11,73,055.10",
      ),
    ).toBeInTheDocument();
  });

  it("explains how every tile is calculated, behind an i button", async () => {
    render(
      <KpiTileGrid
        state={{ status: "ready", data: ALL_DATA }}
        onRetry={vi.fn()}
      />,
    );

    for (const title of [
      "Net sales",
      "Quantity",
      "Return %",
      "Active distributors",
    ]) {
      expect(
        screen.getByRole("button", { name: `How is ${title} calculated?` }),
      ).toBeInTheDocument();
    }
    const info = screen.getByRole("button", {
      name: "How is Return % calculated?",
    });
    expect(info).toHaveAccessibleDescription(
      expect.stringContaining("Returns ÷ gross sales × 100"),
    );
    await userEvent.hover(info);
    expect(screen.getByRole("tooltip")).toHaveTextContent(
      "Returns ÷ gross sales × 100",
    );
  });

  it("shows skeletons while loading, and an error with Retry", async () => {
    const onRetry = vi.fn();
    const { rerender } = render(
      <KpiTileGrid state={{ status: "loading" }} onRetry={onRetry} />,
    );
    expect(screen.getAllByTestId("tile-skeleton")).toHaveLength(4);

    rerender(
      <KpiTileGrid
        state={{ status: "error", message: "We could not load this data." }}
        onRetry={onRetry}
      />,
    );
    expect(screen.getByRole("alert")).toHaveTextContent(
      "We could not load this data.",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Retry key figures" }),
    );
    expect(onRetry).toHaveBeenCalledOnce();
  });
});
