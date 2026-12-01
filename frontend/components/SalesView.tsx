"use client";

import { useEffect, useState } from "react";
import { DataTable } from "@/components/DataTable";
import { FilterBar } from "@/components/FilterBar";
import { Pagination } from "@/components/Pagination";
import { api, type SalesPage } from "@/lib/api";
import { PAGE_SIZE, type SalesFilters } from "@/lib/salesFilters";

/** Connects the filters, table and pagination to the API. */
export function SalesView() {
  const [filters, setFilters] = useState<SalesFilters>({});
  const [page, setPage] = useState(1);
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
        onChange={(changes) => {
          setFilters({ ...filters, ...changes });
          setPage(1);
        }}
        onClear={() => {
          setFilters({});
          setPage(1);
        }}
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
            onPageChange={setPage}
          />
        </>
      )}
    </div>
  );
}
