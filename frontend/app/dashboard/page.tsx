import type { Metadata } from "next";
import { Suspense } from "react";
import {
  DashboardView,
  DashboardViewFallback,
} from "@/components/DashboardView";
import { serverGet } from "@/lib/backend";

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
 * Loads the region and brand lists on the server, so the browser's API calls
 * are left for the KPI tiles and charts (at most 5 on page load). The API
 * returns only the regions and brands this user may see.
 */
async function DashboardWithBrands() {
  // Without a list its filter only offers "All"; the rest still works.
  // Runs on the server, so it sends the token from the session cookie itself.
  const [regions, brands] = await Promise.all([
    serverGet<string[]>("/regions").catch(() => []),
    serverGet<string[]>("/brands").catch(() => []),
  ]);
  return <DashboardView regions={regions} brands={brands} />;
}
