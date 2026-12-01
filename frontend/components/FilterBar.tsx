import type { ReactNode } from "react";
import { CHANNELS, REGIONS, type SalesFilters } from "@/lib/salesFilters";

type FilterBarProps = {
  filters: SalesFilters;
  brands: readonly string[];
  /** Called with only the filter that changed. */
  onChange: (changes: SalesFilters) => void;
  onClear: () => void;
};

const CONTROL_CLASS =
  "h-10 w-full rounded border border-slate-500 bg-white px-2 text-slate-900";

export function FilterBar({
  filters,
  brands,
  onChange,
  onClear,
}: FilterBarProps) {
  // Keep the chosen brand visible even before the brand list has loaded.
  const brandOptions =
    filters.brand && !brands.includes(filters.brand)
      ? [filters.brand, ...brands]
      : brands;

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
          value={filters.region ?? ""}
          onChange={(event) => {
            const { value } = event.target;
            onChange({ region: REGIONS.find((region) => region === value) });
          }}
        >
          <option value="">All</option>
          {REGIONS.map((region) => (
            <option key={region}>{region}</option>
          ))}
        </select>
      </Field>

      <Field id="filter-brand" label="Brand">
        <select
          id="filter-brand"
          className={CONTROL_CLASS}
          value={filters.brand ?? ""}
          onChange={(event) =>
            onChange({ brand: event.target.value || undefined })
          }
        >
          <option value="">All</option>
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

      <Field id="filter-date-from" label="From">
        <input
          id="filter-date-from"
          type="date"
          className={CONTROL_CLASS}
          value={filters.date_from ?? ""}
          onChange={(event) =>
            onChange({ date_from: event.target.value || undefined })
          }
        />
      </Field>

      <Field id="filter-date-to" label="To">
        <input
          id="filter-date-to"
          type="date"
          className={CONTROL_CLASS}
          value={filters.date_to ?? ""}
          onChange={(event) =>
            onChange({ date_to: event.target.value || undefined })
          }
        />
      </Field>

      <div className="flex items-end">
        <button
          type="button"
          className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100"
          onClick={onClear}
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
