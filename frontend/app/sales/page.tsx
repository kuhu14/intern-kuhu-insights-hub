import type { Metadata } from "next";
import { Suspense } from "react";
import { SalesView, SalesViewFallback } from "@/components/SalesView";

export const metadata: Metadata = { title: "Sales" };

export default function SalesPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Sales</h1>
      {/* The URL's filters are only known in the browser, so this part waits. */}
      <Suspense fallback={<SalesViewFallback />}>
        <SalesView />
      </Suspense>
    </>
  );
}
