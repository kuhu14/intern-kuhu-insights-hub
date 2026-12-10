import Link from "next/link";

export default function HomePage() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Welcome to Insights Hub</h1>
      <p className="mt-2 max-w-prose text-slate-700">
        Explore secondary sales by region, brand, channel and date. All data is
        synthetic.
      </p>
      <Link
        href="/sales"
        className="mt-4 inline-block rounded bg-blue-700 px-4 py-2 font-medium text-white hover:bg-blue-800"
      >
        View sales
      </Link>
    </>
  );
}
