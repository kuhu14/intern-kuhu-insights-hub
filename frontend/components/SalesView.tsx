"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { DataTable } from "@/components/DataTable";
import { FilterBar } from "@/components/FilterBar";
import { Pagination } from "@/components/Pagination";
import { api, type SalesPage } from "@/lib/api";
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

/** Connects the URL, filters, table and pagination to the API. */
export function SalesView() {
  const search = useSearchParams().toString();
  const { filters, page } = useMemo(() => parseSalesState(search), [search]);
  const [brands, setBrands] = useState<string[]>([]);
  const [result, setResult] = useState<SalesPage | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api
      .brands(controller.signal)
      .then(setBrands)
      .catch(() => {
        // Without the list the filter only offers "All"; the table still works.
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    // Cancel the old request when a filter changes, so a slow old response
    // can never replace a newer one.
    const controller = new AbortController();
    api
      .sales({ ...filters, page, page_size: PAGE_SIZE }, controller.signal)
      .then((data) => {
        setResult(data);
        setFailed(false);
      })
      .catch(() => {
        if (!controller.signal.aborted) setFailed(true);
      });
    return () => controller.abort();
  }, [filters, page]);

  return (
    <div className="mt-4 flex flex-col gap-4">
      <FilterBar
        filters={filters}
        brands={brands}
        onChange={changeFilters}
        onClear={() => pushState({ filters: {}, page: 1 })}
      />

      {failed ? (
        <p role="alert">We could not load the sales data.</p>
      ) : result === null ? (
        <p role="status">Loading sales...</p>
      ) : (
        <>
          <p role="status" className="font-medium">
            {result.total.toLocaleString("en-IN")} rows
          </p>
          <DataTable items={result.items} />
          <Pagination
            page={page}
            pageSize={PAGE_SIZE}
            total={result.total}
            onPageChange={changePage}
          />
        </>
      )}
    </div>
  );
}
