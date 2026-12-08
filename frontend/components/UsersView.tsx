"use client";

import { useState } from "react";
import { useSession } from "@/components/SessionContext";
import { api, ApiError, type User } from "@/lib/api";
import { useApiData } from "@/lib/useApiData";

function scopeText(user: User): string {
  return (
    [user.region_scope, user.brand_scope].filter(Boolean).join(", ") ||
    "All data"
  );
}

/** Every user with an Enable / Disable button (needs manage_users). */
export function UsersView() {
  const session = useSession();
  const { state, retry } = useApiData("users", api.users);
  const [message, setMessage] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);

  async function toggle(user: User) {
    const status = user.status === "active" ? "disabled" : "active";
    setBusyId(user.user_id);
    setMessage("");
    try {
      await api.setUserStatus(user.user_id, status);
      setMessage(`${user.username} is now ${status}.`);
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

  return (
    <div className="mt-4 flex flex-col gap-3">
      <p role="status" className="min-h-6 font-medium">
        {message}
      </p>
      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-slate-300">
              <th className="px-3 py-2">Username</th>
              <th className="px-3 py-2">Name</th>
              <th className="px-3 py-2">Role</th>
              <th className="px-3 py-2">Sees</th>
              <th className="px-3 py-2">Status</th>
              <th className="px-3 py-2">
                <span className="sr-only">Action</span>
              </th>
            </tr>
          </thead>
          <tbody>
            {state.data.map((user) => {
              const isSelf = user.user_id === session?.user.user_id;
              return (
                <tr key={user.user_id} className="border-b border-slate-200">
                  <td className="px-3 py-2">{user.username}</td>
                  <td className="px-3 py-2">{user.full_name}</td>
                  <td className="px-3 py-2">{user.role.replace("_", " ")}</td>
                  <td className="px-3 py-2">{scopeText(user)}</td>
                  <td className="px-3 py-2">{user.status}</td>
                  <td className="px-3 py-2">
                    {/* The API also refuses to let you disable yourself. */}
                    {isSelf ? null : (
                      <button
                        type="button"
                        disabled={busyId !== null}
                        aria-label={`${user.status === "active" ? "Disable" : "Enable"} ${user.username}`}
                        className="rounded border border-slate-300 px-3 py-1 hover:bg-slate-100 disabled:opacity-60"
                        onClick={() => toggle(user)}
                      >
                        {user.status === "active" ? "Disable" : "Enable"}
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
