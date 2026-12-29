import type { ReactNode } from "react";

type AuthCardProps = {
  title: string;
  intro: ReactNode;
  children: ReactNode;
};

/** The two-panel card around the login and register forms. */
export function AuthCard({ title, intro, children }: AuthCardProps) {
  return (
    <div className="flex min-h-[calc(100dvh-3rem)] items-center justify-center">
      <div className="grid w-full max-w-4xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm md:min-h-[34rem] md:grid-cols-2">
        <div className="flex flex-col justify-between gap-10 bg-slate-900 p-6 text-white md:p-10">
          <p className="flex items-center gap-2 text-lg font-semibold">
            <LogoMark />
            Insights Hub
          </p>
          <RisingBars />
          <p className="hidden max-w-xs text-2xl leading-snug font-semibold text-balance md:block">
            Every region, brand and month of sales in one place.
          </p>
        </div>

        <div className="flex flex-col justify-center p-6 md:p-10">
          <h1 className="text-2xl font-semibold">{title}</h1>
          <div className="mt-2 text-slate-600">{intro}</div>
          {children}
        </div>
      </div>
    </div>
  );
}

/** The small bar-chart mark next to the name. */
export function LogoMark({ className = "size-6" }: { className?: string }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={className}>
      <rect width="24" height="24" rx="6" className="fill-blue-700" />
      <rect x="5" y="12" width="3.5" height="7" rx="1" className="fill-white" />
      <rect
        x="10.25"
        y="8"
        width="3.5"
        height="11"
        rx="1"
        className="fill-white"
      />
      <rect
        x="15.5"
        y="5"
        width="3.5"
        height="14"
        rx="1"
        className="fill-amber-400"
      />
    </svg>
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
