"use client";

import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import {
  api,
  ApiError,
  type AccessOptions,
  type Permission,
  type User,
} from "@/lib/api";

const PERMISSION_TEXT: Record<Permission, string> = {
  view_dashboard: "Dashboard",
  view_sales: "Sales list",
  export_data: "CSV download",
  use_ai_chat: "AI chat",
  manage_users: "Manage users",
};

// Value of the "every region / brand" choice; the API gets null.
const ALL = "";

function roleText(role: string): string {
  return role.replaceAll("_", " ");
}

/** "the North region and all brands", for the summary line. */
export function scopeSentence(region: string, brand: string): string {
  if (!region && !brand) return "all regions and all brands";
  return [
    region ? `the ${region} region` : "all regions",
    brand ? `the ${brand} brand` : "all brands",
  ].join(" and ");
}

/**
 * A warning when the role is meant for one region or brand but none is set:
 * an empty scope means everything, which is easy to give by mistake.
 */
export function missingScope(
  role: string,
  region: string,
  brand: string,
): string {
  if (role === "regional_manager" && !region) {
    return "A regional manager usually has a region. Without one they see every region.";
  }
  if (role === "brand_manager" && !brand) {
    return "A brand manager usually has a brand. Without one they see every brand.";
  }
  return "";
}

type EditAccessDialogProps = {
  user: User;
  options: AccessOptions;
  onClose: () => void;
  onSaved: (user: User) => void;
};

/**
 * A modal to set one user's role, region and brand. Escape or Cancel closes
 * it, the keyboard focus stays inside while it is open, and the parent puts
 * the focus back on the button that opened it.
 */
export function EditAccessDialog({
  user,
  options,
  onClose,
  onSaved,
}: EditAccessDialogProps) {
  const titleId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);
  const firstFieldRef = useRef<HTMLSelectElement>(null);
  const [role, setRole] = useState(user.role);
  const [region, setRegion] = useState(user.region_scope ?? ALL);
  const [brand, setBrand] = useState(user.brand_scope ?? ALL);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const chosenRole = options.roles.find((option) => option.role === role);
  const changed =
    role !== user.role ||
    region !== (user.region_scope ?? ALL) ||
    brand !== (user.brand_scope ?? ALL);

  useEffect(() => {
    firstFieldRef.current?.focus();
  }, []);

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
        return;
      }
      if (event.key !== "Tab" || !dialogRef.current) return;
      // Keep Tab inside the dialog.
      const focusable = dialogRef.current.querySelectorAll<HTMLElement>(
        "select, button:not([disabled])",
      );
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [onClose]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError("");
    try {
      const saved = await api.setUserAccess(user.user_id, {
        role,
        region_scope: region || null,
        brand_scope: brand || null,
      });
      onSaved(saved);
      return;
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The change could not be saved.",
      );
    }
    setSaving(false);
  }

  return (
    <div
      className="fixed inset-0 z-20 flex items-end justify-center bg-slate-900/40 p-0 sm:items-center sm:p-4"
      onMouseDown={(event) => {
        // A click on the dimmed background closes it, like Cancel.
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="max-h-[100dvh] w-full overflow-y-auto rounded-t-3xl bg-white p-6 shadow-xl sm:max-w-lg sm:rounded-3xl"
      >
        <h2 id={titleId} className="text-xl font-semibold">
          Edit access for {user.full_name}
        </h2>
        <p className="mt-1 text-sm text-slate-600">
          {user.username} · {user.email}
        </p>

        <form onSubmit={handleSubmit} className="mt-6 flex flex-col gap-5">
          <label className="flex flex-col gap-2">
            <span className="font-medium">Role</span>
            <select
              ref={firstFieldRef}
              value={role}
              onChange={(event) => setRole(event.target.value)}
              className="h-11 rounded-xl border border-slate-400 bg-white px-3 capitalize"
            >
              {options.roles.map((option) => (
                <option key={option.role} value={option.role}>
                  {roleText(option.role)}
                </option>
              ))}
            </select>
          </label>
          {chosenRole ? (
            <div className="-mt-2 rounded-xl bg-slate-50 p-3 text-sm">
              <p className="text-slate-700">{chosenRole.description}</p>
              <ul
                aria-label="This role can use"
                className="mt-2 flex flex-wrap gap-1.5"
              >
                {chosenRole.permissions.map((permission) => (
                  <li
                    key={permission}
                    className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-900 ring-1 ring-blue-200 ring-inset"
                  >
                    {PERMISSION_TEXT[permission]}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="flex flex-col gap-2">
              <span className="font-medium">Region</span>
              <select
                value={region}
                onChange={(event) => setRegion(event.target.value)}
                className="h-11 rounded-xl border border-slate-400 bg-white px-3"
              >
                <option value={ALL}>All regions</option>
                {options.regions.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-2">
              <span className="font-medium">Brand</span>
              <select
                value={brand}
                onChange={(event) => setBrand(event.target.value)}
                className="h-11 rounded-xl border border-slate-400 bg-white px-3"
              >
                <option value={ALL}>All brands</option>
                {options.brands.map((name) => (
                  <option key={name} value={name}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          </div>

          <div
            aria-live="polite"
            className="rounded-xl border border-slate-200 p-3 text-sm"
          >
            <p>
              <span className="font-medium">{user.full_name}</span> will have
              the{" "}
              <span className="font-medium capitalize">{roleText(role)}</span>{" "}
              role and see {scopeSentence(region, brand)}.
            </p>
            {missingScope(role, region, brand) ? (
              <p className="mt-2 font-medium text-amber-800">
                {missingScope(role, region, brand)}
              </p>
            ) : null}
            {role === "admin" ? (
              <p className="mt-2 font-medium text-amber-800">
                Admins can manage every user, including you.
              </p>
            ) : null}
            {changed && user.status === "active" ? (
              <p className="mt-2 text-slate-600">
                They are logged out and log in again with the new access.
              </p>
            ) : null}
            {user.status === "pending" ? (
              <p className="mt-2 text-slate-600">
                The account stays pending until you approve it.
              </p>
            ) : null}
          </div>

          <p role="alert" className="min-h-5 text-sm font-medium text-red-700">
            {error}
          </p>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={onClose}
              className="h-11 rounded-xl border border-slate-300 px-4 font-medium hover:bg-slate-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={!changed || saving}
              className="h-11 rounded-xl bg-blue-700 px-4 font-medium text-white hover:bg-blue-800 disabled:opacity-50"
            >
              {saving ? "Saving..." : "Save access"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
