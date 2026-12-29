import { useEffect, useId, useRef } from "react";
import { documentTitle, type Citation } from "@/lib/citations";

type PassagePanelProps = {
  citation: Citation;
  onClose: () => void;
};

/**
 * Week 10, Task 6: the side panel a citation chip opens. It shows the exact
 * text of the cited passage, as search_docs found it, so the user can check
 * the answer against the document. Esc or the Close button closes it; the
 * chat stays usable beside it.
 */
export function PassagePanel({ citation, onClose }: PassagePanelProps) {
  const titleId = useId();
  const closeRef = useRef<HTMLButtonElement>(null);

  // Move the focus into the panel when it opens or shows another passage.
  useEffect(() => {
    closeRef.current?.focus();
  }, [citation]);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const parts = citation.passages.length;
  return (
    <aside
      role="dialog"
      aria-modal="false"
      aria-labelledby={titleId}
      className="fixed inset-y-0 right-0 z-40 flex w-full flex-col border-l border-slate-200 bg-white shadow-xl md:w-[28rem]"
    >
      <div className="flex items-start justify-between gap-3 border-b border-slate-200 p-4">
        <div>
          <p className="text-sm text-slate-600">
            {documentTitle(citation.document)}
          </p>
          <h2 id={titleId} className="text-lg font-semibold">
            {citation.heading}
          </h2>
        </div>
        <button
          ref={closeRef}
          type="button"
          onClick={onClose}
          className="h-9 shrink-0 rounded-lg border border-slate-300 px-3 font-medium hover:bg-slate-100"
        >
          Close
        </button>
      </div>
      <div className="flex-1 overflow-y-auto p-4">
        {citation.passages.map((passage, index) => (
          <section key={passage.chunk_id} className="mb-4">
            {parts > 1 ? (
              <h3 className="mb-1 text-sm font-medium text-slate-600">
                Part {index + 1} of {parts}
              </h3>
            ) : null}
            <blockquote className="rounded-xl bg-slate-50 p-4 leading-relaxed wrap-anywhere whitespace-pre-wrap">
              {passage.text}
            </blockquote>
          </section>
        ))}
        <p className="text-sm text-slate-600">
          Cited as{" "}
          <code className="rounded bg-slate-100 px-1">
            [{citation.document}, {citation.heading}]
          </code>
        </p>
      </div>
    </aside>
  );
}
