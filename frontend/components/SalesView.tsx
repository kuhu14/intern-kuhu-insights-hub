"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { DataTable, type TableState } from "@/components/DataTable";
import { FilterBar } from "@/components/FilterBar";
import { Pagination } from "@/components/Pagination";
import { api, ApiError, type SalesPage } from "@/lib/api";
import {
  PAGE_SIZE,
  parseSalesState,
  toSalesSearch,
  type SalesFilters,
  type SalesState,
} from "@/lib/salesFilters";

/** Put the state in the URL. Next.js then re-renders useSearchParams. */
function pushState(state: SalesState) {
  const search = toSalesSearch(state);
  const url = search ? `/sales?${search}` : "/sales";
  if (url !== window.location.pathname + window.location.search) {
    window.history.pushState(null, "", url);
  }
}

// Both read the URL at the moment of the change, so two quick changes
// (for example both dates) never overwrite each other.
function changeFilters(changes: SalesFilters) {
  const { filters } = parseSalesState(window.location.search);
  pushState({ filters: { ...filters, ...changes }, page: 1 });
}

function changePage(page: number) {
  const { filters } = parseSalesState(window.location.search);
  pushState({ filters, page });
}

function clearFilters() {
  pushState({ filters: {}, page: 1 });
}

function friendlyMessage(error: unknown): string {
  if (error instanceof ApiError && error.status === 422) {
    return "These filters are not valid. Check that the From date is not after the To date.";
  }
  return "We could not load the sales data. Check that the API is running, then try again.";
}

/** The answer to one request, and which request it answers. */
type Outcome = {
  requestKey: string;
  filterKey: string;
  data: SalesPage | null;
  message: string;
};

/** Connects the URL, filters, table and pagination to the API. */
export function SalesView() {
  const search = useSearchParams().toString();
  const { filters, page } = useMemo(() => parseSalesState(search), [search]);
  const [attempt, setAttempt] = useState(0);
  const [brands, setBrands] = useState<string[]>([]);
  const [outcome, setOutcome] = useState<Outcome | null>(null);
  const statusRef = useRef<HTMLParagraphElement>(null);

  const filterKey = toSalesSearch({ filters, page: 1 });
  const requestKey = `${toSalesSearch({ filters, page })}#${attempt}`;

  useEffect(() => {
    const controller = new AbortController();
    api
      .brands(controller.signal)
      .then(setBrands)
      .catch(() => {
        // Without the list the filter only offers "All"; the table still works.
      });
    return () => controller.abort();
  }, [attempt]);

  useEffect(() => {
    // Cancel the old request when a filter changes, so a slow old response
    // can never replace a newer one.
    const controller = new AbortController();
    api
      .sales({ ...filters, page, page_size: PAGE_SIZE }, controller.signal)
      .then((data) => {
        setOutcome({ requestKey, filterKey, data, message: "" });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = friendlyMessage(error);
        setOutcome({ requestKey, filterKey, data: null, message });
      });
    return () => controller.abort();
  }, [filters, page, requestKey, filterKey]);

  // An outcome for an older request means the current one is still loading.
  const current = outcome?.requestKey === requestKey ? outcome : null;
  let state: TableState;
  let statusText = "";
  if (current === null) {
    state = { status: "loading" };
    statusText = "Loading sales...";
  } else if (current.data === null) {
    state = { status: "error", message: current.message };
  } else {
    const { items, total } = current.data;
    state = total === 0 ? { status: "empty" } : { status: "ready", items };
    statusText = `${total.toLocaleString("en-IN")} rows`;
  }

  // While another page of the same results loads, keep the page buttons.
  const total = outcome?.filterKey === filterKey ? outcome.data?.total : 0;

  return (
    <div className="mt-4 flex flex-col gap-4">
      <FilterBar
        filters={filters}
        brands={brands}
        onChange={changeFilters}
        onClear={clearFilters}
      />

      <p
        ref={statusRef}
        role="status"
        tabIndex={-1}
        className="min-h-6 font-medium outline-none"
      >
        {statusText}
      </p>

      <DataTable
        state={state}
        // The clicked button disappears, so move the keyboard focus first.
        onRetry={() => {
          statusRef.current?.focus();
          setAttempt(attempt + 1);
        }}
        onClear={() => {
          statusRef.current?.focus();
          clearFilters();
        }}
      />

      {total ? (
        <Pagination
          page={page}
          pageSize={PAGE_SIZE}
          total={total}
          onPageChange={changePage}
        />
      ) : null}
    </div>
  );
}

function doNothing() {}

/** Shown for a moment until the browser has read the filters from the URL. */
export function SalesViewFallback() {
  return (
    <div className="mt-4 flex flex-col gap-4">
      <FilterBar
        filters={{}}
        brands={[]}
        onChange={doNothing}
        onClear={doNothing}
      />
      <p role="status" className="min-h-6 font-medium">
        Loading sales...
      </p>
      <DataTable
        state={{ status: "loading" }}
        onRetry={doNothing}
        onClear={doNothing}
      />
    </div>
  );
}
