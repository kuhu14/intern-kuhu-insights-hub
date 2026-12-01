import type { Metadata } from "next";

export const metadata: Metadata = { title: "Sales" };

export default function SalesPage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Sales</h1>
      <p className="mt-2 text-slate-700">The sales table will appear here.</p>
    </>
  );
}
