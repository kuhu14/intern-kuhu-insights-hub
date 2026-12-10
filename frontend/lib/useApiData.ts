import { useEffect, useEffectEvent, useState } from "react";
import { ApiError } from "@/lib/api";

export type ApiState<T> =
  | { status: "loading" }
  | { status: "error"; message: string }
  | { status: "ready"; data: T };

function friendlyMessage(error: unknown): string {
  // Not allowed (e.g. a region outside the user's scope): the API says why.
  if (error instanceof ApiError && error.status === 403) {
    return error.message;
  }
  if (error instanceof ApiError && error.status === 422) {
    return "These filters are not valid. Check that the From date is not after the To date.";
  }
  return "We could not load this data. Check that the API is running, then try again.";
}

/**
 * Loads data for one dashboard widget. A new `key` (the filters) starts a new
 * request and cancels the old one, so a slow old answer never replaces a newer
 * one. Every widget calls this on its own, so their requests run in parallel.
 */
export function useApiData<T>(
  key: string,
  load: (signal: AbortSignal) => Promise<T>,
): { state: ApiState<T>; retry: () => void } {
  const [attempt, setAttempt] = useState(0);
  const [outcome, setOutcome] = useState<{
    requestKey: string;
    state: ApiState<T>;
  } | null>(null);
  const requestKey = `${key}#${attempt}`;
  // The latest `load` is used without restarting the request on each render.
  const startLoad = useEffectEvent(load);

  useEffect(() => {
    const controller = new AbortController();
    startLoad(controller.signal)
      .then((data) => {
        setOutcome({ requestKey, state: { status: "ready", data } });
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted) return;
        const message = friendlyMessage(error);
        setOutcome({ requestKey, state: { status: "error", message } });
      });
    return () => controller.abort();
  }, [requestKey]);

  // An outcome for an older request means the current one is still loading.
  const state: ApiState<T> =
    outcome?.requestKey === requestKey ? outcome.state : { status: "loading" };
  return { state, retry: () => setAttempt((count) => count + 1) };
}
