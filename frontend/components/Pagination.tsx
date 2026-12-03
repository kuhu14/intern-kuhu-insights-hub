type PaginationProps = {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
};

export function Pagination({
  page,
  pageSize,
  total,
  onPageChange,
}: PaginationProps) {
  const totalPages = Math.max(1, Math.ceil(total / pageSize));

  return (
    <nav
      aria-label="Pagination"
      className="flex items-center justify-between gap-2"
    >
      <PageButton
        label="Previous"
        disabled={page <= 1}
        onClick={() => onPageChange(Math.min(page - 1, totalPages))}
      />
      <p className="text-sm">
        Page {page} of {totalPages}
      </p>
      <PageButton
        label="Next"
        disabled={page >= totalPages}
        onClick={() => onPageChange(page + 1)}
      />
    </nav>
  );
}

type PageButtonProps = {
  label: "Previous" | "Next";
  disabled: boolean;
  onClick: () => void;
};

function PageButton({ label, disabled, onClick }: PageButtonProps) {
  return (
    // aria-disabled, unlike disabled, keeps the keyboard focus on the button
    // when the first or last page is reached.
    <button
      type="button"
      aria-label={`${label} page`}
      aria-disabled={disabled}
      className="h-10 rounded border border-slate-500 bg-white px-4 font-medium hover:bg-slate-100 aria-disabled:cursor-not-allowed aria-disabled:border-slate-200 aria-disabled:text-slate-400 aria-disabled:hover:bg-white"
      onClick={disabled ? undefined : onClick}
    >
      {label}
    </button>
  );
}
