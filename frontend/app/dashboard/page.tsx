import type { Metadata } from "next";
import { Suspense } from "react";
import {
  DashboardView,
  DashboardViewFallback,
} from "@/components/DashboardView";
import { api } from "@/lib/api";

export const metadata: Metadata = { title: "Dashboard" };

export default function DashboardPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Sales dashboard</h1>
      {/* The brands come from the API and the filters from the URL, so this
          part is filled in at request time. */}
      <Suspense fallback={<DashboardViewFallback />}>
        <DashboardWithBrands />
      </Suspense>
    </>
  );
}

/**
 * Loads the brand list on the server, so the browser's API calls are left
 * for the KPI tiles and charts (at most 5 on page load).
 */
async function DashboardWithBrands() {
  // Without the list the Brand filter only offers "All"; the rest still works.
  const brands = await api.brands().catch(() => []);
  return <DashboardView brands={brands} />;
}
