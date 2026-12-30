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

/**
 * The app's mark: a hub of three points joined to an amber centre. The same
 * drawing is app/icon.svg (browser tab) and the PNGs in public/icons (taskbar).
 */
export function LogoMark({ className = "size-6" }: { className?: string }) {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" className={className}>
      <rect width="24" height="24" rx="6" className="fill-blue-700" />
      <g className="stroke-white" strokeWidth="1.6" strokeLinecap="round">
        <line x1="12" y1="12" x2="12" y2="5.5" />
        <line x1="12" y1="12" x2="17.63" y2="15.25" />
        <line x1="12" y1="12" x2="6.37" y2="15.25" />
      </g>
      <circle cx="12" cy="5.5" r="2.1" className="fill-white" />
      <circle cx="17.63" cy="15.25" r="2.1" className="fill-white" />
      <circle cx="6.37" cy="15.25" r="2.1" className="fill-white" />
      <circle
        cx="12"
        cy="12"
        r="3.2"
        strokeWidth="1"
        className="fill-amber-400 stroke-blue-700"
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
