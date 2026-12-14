import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = { title: "Login" };

export default function LoginPage() {
  return (
    <div className="flex min-h-[calc(100dvh-3rem)] items-center justify-center">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-slate-200 bg-white md:min-h-[32rem] md:grid-cols-2">
        <div className="flex flex-col justify-between gap-10 bg-slate-900 p-6 text-white md:p-10">
          <p className="text-lg font-semibold">Insights Hub</p>
          <RisingBars />
          <p className="hidden max-w-xs text-2xl leading-snug font-semibold text-balance md:block">
            Every region, brand and month of sales in one place.
          </p>
        </div>

        <div className="flex flex-col justify-center p-6 md:p-10">
          <h1 className="text-2xl font-semibold">Log in</h1>
          <p className="mt-2 text-slate-600">
            Use the username and password you were given.
          </p>
          {/* The form reads ?next= from the URL, only known per request. */}
          <Suspense fallback={null}>
            <LoginForm />
          </Suspense>
        </div>
      </div>
    </div>
  );
}

/** Decoration only: a simple bar chart, not real figures. */
function RisingBars() {
  const heights = [34, 52, 44, 68, 60, 84, 100];
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 268 100"
      className="hidden w-full md:block"
    >
      {heights.map((height, index) => (
        <rect
          key={index}
          x={index * 40}
          y={100 - height}
          width={28}
          height={height}
          rx={6}
          className={
            index === heights.length - 1 ? "fill-amber-400" : "fill-slate-700"
          }
        />
      ))}
    </svg>
  );
}
