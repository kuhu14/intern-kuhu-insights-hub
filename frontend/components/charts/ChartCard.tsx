import { useId, type ReactNode } from "react";
import type { ApiState } from "@/lib/useApiData";

type ChartCardProps<T> = {
  /** The question the chart answers. */
  title: string;
  state: ApiState<T>;
  onRetry: () => void;
  /** Draws the chart once the data has loaded. */
  children: (data: T) => ReactNode;
};

/**
 * The frame every chart shares: title, then a skeleton, an error with Retry,
 * or the chart. The card has a fixed height, so the page never jumps.
 */
export function ChartCard<T>({
  title,
  state,
  onRetry,
  children,
}: ChartCardProps<T>) {
  const headingId = useId();
  return (
    <section
      aria-labelledby={headingId}
      aria-busy={state.status === "loading"}
      className="flex h-[26rem] min-w-0 flex-col rounded border border-slate-200 bg-white p-4"
    >
      <h2 id={headingId} className="font-semibold">
        {title}
      </h2>

      <div className="mt-3 min-h-0 flex-1">
        {state.status === "loading" && (
          <div
            aria-hidden="true"
            data-testid="chart-skeleton"
            className="h-full w-full animate-pulse rounded bg-slate-100 motion-reduce:animate-none"
          />
        )}

        {state.status === "error" && (
          <div className="flex h-full flex-col items-start justify-center gap-3">
            <p role="alert" className="text-red-700">
              {state.message}
            </p>
            <button
              type="button"
              aria-label={`Retry: ${title}`}
              className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100"
              onClick={onRetry}
            >
              Retry
            </button>
          </div>
        )}

        {state.status === "ready" && children(state.data)}
      </div>
    </section>
  );
}
