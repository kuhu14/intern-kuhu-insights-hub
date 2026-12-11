import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardView } from "./DashboardView";

// Next.js is not running in these tests, so this stand-in for useSearchParams
// re-renders when the URL changes, as the real one does.
vi.mock("next/navigation", async () => {
  const { useSyncExternalStore } = await import("react");
  const subscribe = (onChange: () => void) => {
    window.addEventListener("urlchange", onChange);
    return () => window.removeEventListener("urlchange", onChange);
  };
  return {
    useSearchParams: () =>
      new URLSearchParams(
        useSyncExternalStore(subscribe, () => window.location.search),
      ),
  };
});

const REGIONS = ["East", "North", "South", "West"];
const BRANDS = ["Navratna", "Zandu"];

let requests: string[];

/** A fake API. South has smaller numbers than all regions together. */
async function fakeFetch(input: string) {
  const url = new URL(input.replace("/api/backend", ""), "http://localhost");
  requests.push(url.pathname + url.search);
  const south = url.searchParams.get("region") === "South";

  if (url.pathname === "/kpis") {
    return Response.json({
      net_sales: south ? 15657120.63 : 60984552.24,
      quantity: south ? 143860 : 568254,
      gross_sales: south ? 15710450.67 : 61173055.1,
      returns_value: south ? 53330.04 : 188502.86,
      return_pct: south ? 0.34 : 0.31,
      active_distributors: south ? 6 : 24,
      active_skus: 23,
    });
  }
  const group = (key: string, label: string, value: number) => ({
    key,
    label,
    net_value: value,
    quantity: 1,
    row_count: 1,
  });
  const groups = {
    month: [group("2025-04", "2025-04", south ? 761227.41 : 3158293.16)],
    region: south
      ? [group("South", "South", 15657120.63)]
      : [
          group("West", "West", 18726486.86),
          group("East", "East", 11979450.64),
        ],
    sku: [group("EM-1007", "Kesh King Ayurvedic Oil 200 ml", 3956206.23)],
    brand: [group("Navratna", "Navratna", south ? 3366084.21 : 13977896.17)],
  }[url.searchParams.get("group_by") ?? "month"];
  return Response.json({
    net_value: south ? 15657120.63 : 60984552.24,
    quantity: 1,
    row_count: 100,
    groups,
  });
}

function renderAt(url: string) {
  window.history.replaceState(null, "", url);
  render(<DashboardView regions={REGIONS} brands={BRANDS} />);
}

/** Open a chart's table view and return its rows as text. */
async function tableRows(title: string) {
  const card = screen.getByRole("region", { name: title });
  await userEvent.click(
    within(card).getByRole("button", { name: "View as table" }),
  );
  const rows = within(card).getAllByRole("row").slice(1);
  return rows.map((row) => row.textContent);
}

beforeEach(() => {
  requests = [];
  vi.stubGlobal("fetch", vi.fn(fakeFetch));
  const pushState = window.history.pushState.bind(window.history);
  vi.spyOn(window.history, "pushState").mockImplementation((...args) => {
    pushState(...args);
    window.dispatchEvent(new Event("urlchange"));
  });
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

describe("DashboardView", () => {
  it("loads every widget with exactly 5 API calls", async () => {
    renderAt("/dashboard");

    expect(screen.getAllByTestId("tile-skeleton")).toHaveLength(4);
    expect(screen.getAllByTestId("chart-skeleton")).toHaveLength(4);
    expect(await screen.findByText("₹6.10 Cr")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryAllByTestId("chart-skeleton")).toHaveLength(0),
    );

    expect(requests.sort()).toEqual([
      "/kpis",
      "/sales/summary?group_by=brand&order=desc",
      "/sales/summary?group_by=month",
      "/sales/summary?group_by=region&order=desc",
      "/sales/summary?group_by=sku&order=desc&limit=10",
    ]);
  });

  it("changes every tile and chart together and keeps the filter in the URL", async () => {
    renderAt("/dashboard");
    await screen.findByText("₹6.10 Cr");
    requests = [];

    await userEvent.selectOptions(screen.getByLabelText("Region"), "South");

    expect(window.location.search).toBe("?region=South");
    expect(screen.getByRole("status")).toHaveTextContent(
      "Showing Region South",
    );
    expect(await screen.findByText("₹1.57 Cr")).toBeInTheDocument();
    await waitFor(() => expect(requests).toHaveLength(5));
    expect(requests.every((url) => url.includes("region=South"))).toBe(true);

    expect(await tableRows("Which region has the highest net sales?")).toEqual([
      "South₹1,56,57,120.63",
    ]);
    expect(
      await tableRows("What share of net sales does each brand have?"),
    ).toEqual(["Navratna21.50%₹33,66,084.21"]);
  });

  it("restores the filters from the URL", async () => {
    renderAt("/dashboard?region=South&brand=Navratna");

    expect(screen.getByLabelText("Region")).toHaveValue("South");
    expect(screen.getByLabelText("Brand")).toHaveValue("Navratna");
    expect(screen.queryByLabelText("Returns")).not.toBeInTheDocument();
    expect(await screen.findByText("₹1.57 Cr")).toBeInTheDocument();
    expect(requests).toContain("/kpis?region=South&brand=Navratna");
  });
});
