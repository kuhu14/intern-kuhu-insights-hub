import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { SalesView } from "./SalesView";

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

const SALE = {
  invoice_no: "TEST-1",
  invoice_date: "2025-04-01",
  region: "West",
  state: "Gujarat",
  dist_code: "D001",
  distributor_name: "Test Traders",
  sku_code: "EM-0001",
  sku_name: "Test Oil 100 ml",
  brand: "Navratna",
  channel: "Chemist",
  qty: 5,
  net_value: 100,
  is_return: false,
};

let salesRequests: URLSearchParams[];
let apiIsDown: boolean;

/** A fake API: 1,359 rows for West, none from 2030, otherwise 5,418. */
async function fakeFetch(input: string) {
  const { pathname, searchParams } = new URL(
    input.replace("/api/backend", ""),
    "http://localhost",
  );
  if (pathname === "/sales") salesRequests.push(searchParams);
  if (apiIsDown) throw new TypeError("Failed to fetch");
  if (pathname === "/brands") return Response.json(["Navratna", "Zandu"]);
  if (pathname === "/regions") {
    return Response.json(["East", "North", "South", "West"]);
  }

  const isEmpty = (searchParams.get("date_from") ?? "") >= "2030";
  const total = searchParams.get("region") === "West" ? 1359 : 5418;
  return Response.json({
    items: isEmpty ? [] : [SALE],
    page: Number(searchParams.get("page")),
    page_size: 50,
    total: isEmpty ? 0 : total,
  });
}

function renderAt(url: string) {
  window.history.replaceState(null, "", url);
  render(<SalesView />);
}

beforeEach(() => {
  salesRequests = [];
  apiIsDown = false;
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

describe("SalesView", () => {
  it("shows a loading state, then the number of rows", async () => {
    renderAt("/sales");

    expect(screen.getByRole("status")).toHaveTextContent("Loading sales...");
    expect(screen.getByTestId("skeleton")).toBeInTheDocument();
    expect(await screen.findByText("5,418 rows")).toBeInTheDocument();
    expect(screen.queryByTestId("skeleton")).not.toBeInTheDocument();
  });

  it("puts the chosen region in the URL and goes back to page 1", async () => {
    renderAt("/sales?page=2");
    await screen.findByText("Page 2 of 109");

    await userEvent.selectOptions(screen.getByLabelText("Region"), "West");

    expect(await screen.findByText("1,359 rows")).toBeInTheDocument();
    expect(window.location.search).toBe("?region=West");
    expect(salesRequests.at(-1)?.get("region")).toBe("West");
    expect(screen.getByText("Page 1 of 28")).toBeInTheDocument();
  });

  it("restores the filters and page from the URL", async () => {
    renderAt("/sales?region=West&brand=Navratna&is_return=false&page=2");

    expect(await screen.findByText("Page 2 of 28")).toBeInTheDocument();
    expect(screen.getByLabelText("Region")).toHaveValue("West");
    expect(screen.getByLabelText("Brand")).toHaveValue("Navratna");
    expect(screen.getByLabelText("Returns")).toHaveValue("false");
  });

  it("keeps the filters in the URL when the page changes", async () => {
    renderAt("/sales?region=West");
    await screen.findByText("1,359 rows");

    await userEvent.click(screen.getByRole("button", { name: "Next page" }));

    expect(await screen.findByText("Page 2 of 28")).toBeInTheDocument();
    expect(window.location.search).toBe("?region=West&page=2");
  });

  it("waits for a pause in typing before using a date", async () => {
    renderAt("/sales");
    await screen.findByText("5,418 rows");
    const input = screen.getByLabelText("From date");

    for (const year of ["0002", "0020", "0203", "2025"]) {
      fireEvent.change(input, { target: { value: `${year}-06-01` } });
    }
    expect(window.location.search).toBe("");

    await waitFor(() =>
      expect(window.location.search).toBe("?date_from=2025-06-01"),
    );
    await screen.findByText("5,418 rows");
    // One request for the first load and only one for the finished date.
    expect(salesRequests).toHaveLength(2);
  });

  it("shows the empty state, and Clear filters brings the rows back", async () => {
    renderAt("/sales?date_from=2030-01-01&date_to=2030-01-31");
    const message = await screen.findByText("No sales match these filters");

    const buttons = screen.getAllByRole("button", { name: "Clear filters" });
    await userEvent.click(buttons[buttons.length - 1]);

    expect(await screen.findByText("5,418 rows")).toBeInTheDocument();
    expect(message).not.toBeInTheDocument();
    expect(window.location.search).toBe("");
  });

  it("sorts all rows by a column, from page 1, and keeps it in the URL", async () => {
    renderAt("/sales?region=West&page=3");
    await screen.findByText("Page 3 of 28");

    await userEvent.click(
      screen.getByRole("button", { name: "Net value (₹)" }),
    );

    expect(
      await screen.findByText("1,359 rows, sorted by net value, largest first"),
    ).toBeInTheDocument();
    expect(window.location.search).toBe(
      "?region=West&sort_by=net_value&order=desc",
    );
    // The API sorts every matching row, then sends page 1.
    const request = salesRequests.at(-1);
    expect(request?.get("sort_by")).toBe("net_value");
    expect(request?.get("order")).toBe("desc");
    expect(request?.get("page")).toBe("1");

    // A second click flips the direction; a filter change keeps the sort.
    await userEvent.click(
      screen.getByRole("button", { name: "Net value (₹)" }),
    );
    await screen.findByText("1,359 rows, sorted by net value, smallest first");
    await userEvent.selectOptions(screen.getByLabelText("Region"), "");
    expect(
      await screen.findByText(
        "5,418 rows, sorted by net value, smallest first",
      ),
    ).toBeInTheDocument();
    expect(window.location.search).toBe("?sort_by=net_value&order=asc");
  });

  it("shows an error, and Retry works once the API is back", async () => {
    apiIsDown = true;
    renderAt("/sales");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "We could not load the sales data.",
    );

    apiIsDown = false;
    await userEvent.click(screen.getByRole("button", { name: "Retry" }));

    expect(await screen.findByText("5,418 rows")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });
});
