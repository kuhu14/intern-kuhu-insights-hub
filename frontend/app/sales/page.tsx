import type { Metadata } from "next";
import { SalesView } from "@/components/SalesView";

export const metadata: Metadata = { title: "Sales" };

export default function SalesPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Sales</h1>
      <SalesView />
    </>
  );
}
