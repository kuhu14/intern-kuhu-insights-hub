import { useState, type ReactNode } from "react";
import { DateInput } from "@/components/DateInput";
import { useSession } from "@/components/SessionContext";
import { CHANNELS, REGIONS, type SalesFilters } from "@/lib/salesFilters";

type FilterBarProps = {
  filters: SalesFilters;
  /** The regions the user may see, from GET /regions (already scoped). */
  regions: readonly string[];
  /** The brands the user may see, from GET /brands (already scoped). */
  brands: readonly string[];
  /** Called with only the filter that changed. */
  onChange: (changes: SalesFilters) => void;
  onClear: () => void;
  /** The dashboard has no Returns filter, so it turns this off. */
  showReturns?: boolean;
};

const CONTROL_CLASS =
  "h-10 w-full rounded border border-slate-500 bg-white px-2 text-slate-900";

/**
 * The options a dropdown offers. A user limited to one region or brand gets
 * only that one, so options they may not open are never shown.
 */
function optionsFor(
  available: readonly string[],
  scope: string | null | undefined,
  chosen: string | null | undefined,
): readonly string[] {
  if (scope) return [scope];
  // Keep the chosen value visible until the list has loaded.
  if (chosen && !available.includes(chosen)) return [chosen, ...available];
  return available;
}

export function FilterBar({
  filters,
  regions,
  brands,
  onChange,
  onClear,
  showReturns = true,
}: FilterBarProps) {
  // A new key resets the date inputs, dropping a date still being typed.
  const [clearCount, setClearCount] = useState(0);

  // Scoped users (regional and brand managers) only get their own option and
  // no "All". The API applies the same scope, whatever the URL says. Until the
  // session has loaded, a list with one entry (the API scopes the lists) is
  // treated the same way, so "All" never shows up for them.
  const user = useSession()?.user;
  const regionScope =
    user?.region_scope ?? (regions.length === 1 ? regions[0] : undefined);
  const brandScope =
    user?.brand_scope ?? (brands.length === 1 ? brands[0] : undefined);
  const regionOptions = optionsFor(regions, regionScope, filters.region);
  const brandOptions = optionsFor(brands, brandScope, filters.brand);

  return (
    <form
      aria-label="Sales filters"
      className="grid grid-cols-1 gap-3 rounded border border-slate-200 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4"
      onSubmit={(event) => event.preventDefault()}
    >
      <Field id="filter-region" label="Region">
        <select
          id="filter-region"
          className={CONTROL_CLASS}
          value={filters.region ?? regionScope ?? ""}
          onChange={(event) => {
            const { value } = event.target;
            onChange({ region: REGIONS.find((region) => region === value) });
          }}
        >
          {regionScope ? null : <option value="">All</option>}
          {regionOptions.map((region) => (
            <option key={region}>{region}</option>
          ))}
        </select>
      </Field>

      <Field id="filter-brand" label="Brand">
        <select
          id="filter-brand"
          className={CONTROL_CLASS}
          value={filters.brand ?? brandScope ?? ""}
          onChange={(event) =>
            onChange({ brand: event.target.value || undefined })
          }
        >
          {brandScope ? null : <option value="">All</option>}
          {brandOptions.map((brand) => (
            <option key={brand}>{brand}</option>
          ))}
        </select>
      </Field>

      <Field id="filter-channel" label="Channel">
        <select
          id="filter-channel"
          className={CONTROL_CLASS}
          value={filters.channel ?? ""}
          onChange={(event) => {
            const { value } = event.target;
            onChange({ channel: CHANNELS.find((name) => name === value) });
          }}
        >
          <option value="">All</option>
          {CHANNELS.map((channel) => (
            <option key={channel}>{channel}</option>
          ))}
        </select>
      </Field>

      {showReturns && (
        <Field id="filter-is-return" label="Returns">
          <select
            id="filter-is-return"
            className={CONTROL_CLASS}
            value={String(filters.is_return ?? "")}
            onChange={(event) => {
              const { value } = event.target;
              onChange({ is_return: value ? value === "true" : undefined });
            }}
          >
            <option value="">All</option>
            <option value="true">Yes</option>
            <option value="false">No</option>
          </select>
        </Field>
      )}

      <Field id="filter-date-from" label="From date">
        <DateInput
          key={clearCount}
          id="filter-date-from"
          className={CONTROL_CLASS}
          value={filters.date_from ?? ""}
          onChange={(value) => onChange({ date_from: value || undefined })}
        />
      </Field>

      <Field id="filter-date-to" label="To date">
        <DateInput
          key={clearCount}
          id="filter-date-to"
          className={CONTROL_CLASS}
          value={filters.date_to ?? ""}
          onChange={(value) => onChange({ date_to: value || undefined })}
        />
      </Field>

      <div className="flex items-end">
        <button
          type="button"
          className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100"
          onClick={() => {
            setClearCount(clearCount + 1);
            onClear();
          }}
        >
          Clear filters
        </button>
      </div>
    </form>
  );
}

type FieldProps = {
  id: string;
  label: string;
  children: ReactNode;
};

function Field({ id, label, children }: FieldProps) {
  return (
    <div className="min-w-0">
      <label htmlFor={id} className="mb-1 block text-sm font-medium">
        {label}
      </label>
      {children}
    </div>
  );
}
