"use client";

import { useState } from "react";
import { useSession } from "@/components/SessionContext";
import { api, ApiError, type User, type UserStatus } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";

function scopeText(user: User): string {
  return (
    [user.region_scope, user.brand_scope].filter(Boolean).join(", ") ||
    "All data"
  );
}

function roleText(role: string): string {
  return role.replaceAll("_", " ");
}

const BADGE: Record<UserStatus, string> = {
  active: "bg-emerald-50 text-emerald-800 ring-emerald-200",
  disabled: "bg-slate-100 text-slate-700 ring-slate-300",
  pending: "bg-amber-50 text-amber-900 ring-amber-300",
};

export function StatusBadge({ status }: { status: UserStatus }) {
  return (
    <span
      className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${BADGE[status]}`}
    >
      {status}
    </span>
  );
}

const DONE: Record<UserStatus, string> = {
  active: "is now active",
  disabled: "is now disabled",
  pending: "is pending",
};

/**
 * Every user (needs manage_users). Sign-ups waiting for approval come first,
 * with Approve and Reject; everyone else has Enable or Disable.
 */
export function UsersView() {
  const session = useSession();
  const { state, retry } = useApiData("users", api.users);
  const [message, setMessage] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);

  async function setStatus(user: User, status: "active" | "disabled") {
    setBusyId(user.user_id);
    setMessage("");
    try {
      await api.setUserStatus(user.user_id, status);
      const action =
        user.status === "pending"
          ? status === "active"
            ? "was approved"
            : "was rejected"
          : DONE[status];
      setMessage(`${user.username} ${action}.`);
      retry(); // load the list again
    } catch (error) {
      setMessage(
        error instanceof ApiError
          ? error.message
          : "The change could not be saved.",
      );
    }
    setBusyId(null);
  }

  if (state.status === "loading") {
    return (
      <p role="status" className="mt-4">
        Loading users...
      </p>
    );
  }
  if (state.status === "error") {
    return (
      <p role="alert" className="mt-4 font-medium text-red-700">
        {state.message}
      </p>
    );
  }

  const pendingUsers = state.data.filter((user) => user.status === "pending");
  const otherUsers = state.data.filter((user) => user.status !== "pending");
  const activeCount = otherUsers.filter((u) => u.status === "active").length;

  return (
    <div className="mt-4 flex flex-col gap-4">
      <div className="flex flex-col gap-3">
        <dl className="grid grid-cols-3 gap-3 sm:max-w-lg">
          <Count label="Active" value={activeCount} />
          <Count label="Disabled" value={otherUsers.length - activeCount} />
          <Count label="Waiting" value={pendingUsers.length} highlight />
        </dl>
        <p role="status" className="min-h-6 font-medium">
          {message}
        </p>
      </div>

      {pendingUsers.length > 0 ? (
        <section
          aria-labelledby="pending-heading"
          className="rounded-2xl border border-amber-300 bg-amber-50/60 p-4"
        >
          <h2 id="pending-heading" className="text-lg font-semibold">
            Waiting for approval ({pendingUsers.length})
          </h2>
          <p className="mt-1 max-w-prose text-sm text-slate-700">
            Approving makes the account an active viewer that sees all regions
            and brands. Reject anyone you do not recognise.
          </p>
          <ul className="mt-3 flex flex-col gap-2">
            {pendingUsers.map((user) => (
              <li
                key={user.user_id}
                className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-xl border border-amber-200 bg-white px-3 py-3 sm:px-4"
              >
                <div className="min-w-0 flex-1">
                  <p className="font-medium">
                    {user.full_name}{" "}
                    <span className="font-normal text-slate-600">
                      ({user.username})
                    </span>
                  </p>
                  <p className="truncate text-sm text-slate-600">
                    {user.email}
                  </p>
                </div>
                <div className="flex gap-2">
                  <button
                    type="button"
                    disabled={busyId !== null}
                    aria-label={`Approve ${user.username}`}
                    className="rounded-lg bg-emerald-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-emerald-800 disabled:opacity-60"
                    onClick={() => setStatus(user, "active")}
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    disabled={busyId !== null}
                    aria-label={`Reject ${user.username}`}
                    className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm font-medium hover:bg-slate-100 disabled:opacity-60"
                    onClick={() => setStatus(user, "disabled")}
                  >
                    Reject
                  </button>
                </div>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <div className="overflow-x-auto rounded-2xl border border-slate-200 bg-white">
        <table className="min-w-full border-collapse text-left text-sm">
          <thead className="bg-slate-50">
            <tr className="border-b border-slate-200">
              <th className="px-3 py-3 font-semibold sm:px-4">Username</th>
              <th className="hidden px-3 py-3 font-semibold sm:px-4 md:table-cell">
                Name
              </th>
              <th className="px-3 py-3 font-semibold sm:px-4">Role</th>
              <th className="hidden px-3 py-3 font-semibold sm:table-cell sm:px-4">
                Sees
              </th>
              <th className="hidden px-3 py-3 font-semibold sm:table-cell sm:px-4">
                Status
              </th>
              <th className="px-3 py-3 sm:px-4">
                <span className="sr-only">Action</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {otherUsers.map((user) => {
              const isSelf = user.user_id === session?.user.user_id;
              const next = user.status === "active" ? "disabled" : "active";
              return (
                <tr
                  key={user.user_id}
                  className="border-b border-slate-100 last:border-0 hover:bg-slate-50"
                >
                  <td className="px-3 py-2.5 font-medium sm:px-4">
                    {user.username}
                    {isSelf ? (
                      <span className="ml-2 text-xs font-normal text-slate-500">
                        (you)
                      </span>
                    ) : null}
                    {/* Below 768 px the Name column folds in here. */}
                    <span className="block text-xs font-normal text-slate-600 md:hidden">
                      {user.full_name}
                    </span>
                  </td>
                  <td className="hidden px-3 py-2.5 sm:px-4 md:table-cell">
                    {user.full_name}
                  </td>
                  <td className="px-3 py-2.5 sm:px-4">
                    <span className="capitalize">{roleText(user.role)}</span>
                    {/* Below 640 px the Sees and Status columns fold in here. */}
                    <span className="block text-xs text-slate-600 sm:hidden">
                      {scopeText(user)}
                    </span>
                    <span className="mt-1 block sm:hidden">
                      <StatusBadge status={user.status} />
                    </span>
                  </td>
                  <td className="hidden px-3 py-2.5 sm:table-cell sm:px-4">
                    {scopeText(user)}
                  </td>
                  <td className="hidden px-3 py-2.5 sm:table-cell sm:px-4">
                    <StatusBadge status={user.status} />
                  </td>
                  <td className="px-3 py-2.5 text-right sm:px-4">
                    {/* The API also refuses to let you disable yourself. */}
                    {isSelf ? null : (
                      <button
                        type="button"
                        disabled={busyId !== null}
                        aria-label={`${next === "disabled" ? "Disable" : "Enable"} ${user.username}`}
                        className="rounded-lg border border-slate-300 px-3 py-1 hover:bg-slate-100 disabled:opacity-60"
                        onClick={() => setStatus(user, next)}
                      >
                        {next === "disabled" ? "Disable" : "Enable"}
                      </button>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Count({
  label,
  value,
  highlight = false,
}: {
  label: string;
  value: number;
  highlight?: boolean;
}) {
  const strong = highlight && value > 0;
  return (
    <div
      className={`rounded-xl border px-3 py-3 sm:px-4 ${strong ? "border-amber-300 bg-amber-50" : "border-slate-200 bg-white"}`}
    >
      <dt className="text-sm text-slate-600">{label}</dt>
      <dd className="text-2xl font-semibold">{value}</dd>
    </div>
  );
}
