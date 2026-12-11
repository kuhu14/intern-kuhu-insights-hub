import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Page not found" };

/** Any address that is not a page, e.g. a mistyped one or an old bookmark. */
export default function NotFound() {
  return (
    <>
      <h1 className="text-2xl font-semibold">Page not found</h1>
      <p className="mt-2 max-w-prose text-slate-700">
        There is no page at this address. It may be mistyped or from an old
        bookmark. Use the menu, or go to the home page.
      </p>
      <Link
        href="/"
        className="mt-4 inline-block rounded bg-blue-700 px-4 py-2 font-medium text-white hover:bg-blue-800"
      >
        Go to the home page
      </Link>
    </>
  );
}
