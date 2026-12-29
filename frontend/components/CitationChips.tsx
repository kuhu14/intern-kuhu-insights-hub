import { documentTitle, type Citation } from "@/lib/citations";

type CitationChipsProps = {
  citations: Citation[];
  /** The chip whose passage is open in the side panel, if any. */
  openKey: string | null;
  onOpen: (citation: Citation, chip: HTMLButtonElement) => void;
};

/** The key of a chip: its document and heading. */
export function citationKey(citation: Citation): string {
  return `${citation.document}\n${citation.heading}`;
}

/**
 * Week 10, Task 6: one chip under the answer for each passage it cites.
 * Clicking a chip opens the passage in the side panel (PassagePanel).
 */
export function CitationChips({
  citations,
  openKey,
  onOpen,
}: CitationChipsProps) {
  if (citations.length === 0) return null;
  return (
    <div className="flex flex-wrap items-center gap-2">
      {/* The list below is named "Sources" for screen readers. */}
      <span className="text-sm text-slate-600" aria-hidden="true">
        Sources:
      </span>
      <ul className="flex flex-wrap gap-2" aria-label="Sources">
        {citations.map((citation) => {
          const key = citationKey(citation);
          return (
            <li key={key}>
              <button
                type="button"
                aria-haspopup="dialog"
                aria-expanded={openKey === key}
                title={`[${citation.document}, ${citation.heading}]`}
                onClick={(event) => onOpen(citation, event.currentTarget)}
                className={`flex max-w-[18rem] items-baseline gap-1.5 rounded-full border px-3 py-1 text-left text-sm hover:bg-blue-100 ${
                  openKey === key
                    ? "border-blue-700 bg-blue-50"
                    : "border-slate-300 bg-slate-50"
                }`}
              >
                <span className="truncate font-medium">{citation.heading}</span>
                <span className="truncate text-slate-600">
                  {documentTitle(citation.document)}
                </span>
              </button>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
