/**
 * Citation chips (Week 10, Task 6): which passages an answer cites.
 *
 * The chat's doc_result event carries every passage search_docs found; the
 * answer cites some of them as [document, heading], in the text or in the
 * "Sources: [...]" line the app adds. A chip is shown for each passage cited,
 * in the order the answer first cites it, and opens that passage's exact text.
 */

/** A passage search_docs found, as the doc_result event sends it. */
export type DocHit = {
  chunk_id: number;
  document: string; // e.g. returns_and_claims_policy
  heading: string; // e.g. Damage in transit
  chunk_index: number; // a long section is split into chunks 0, 1, ...
  text: string;
  score: number; // cosine similarity, higher is closer
};

/** One chip: a [document, heading] the answer cites, and its passage(s). */
export type Citation = {
  document: string;
  heading: string;
  passages: DocHit[]; // the section's chunks, in order
};

// [document, heading]: the document has no comma; the heading may hold
// brackets of its own, such as "Summer cooling scheme (April to June 2026)".
const CITATION = /\[([^[\],]+),\s*([^[\]]+)\]/g;
const SOURCE_LABEL = /^\s*(?:sources?|citation)\s*:\s*/i;

/** Case, spaces, underscores and a .md ending do not matter. */
function norm(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/\.md$/, "")
    .replace(/_/g, " ")
    .replace(/\s+/g, " ");
}

/** "returns_and_claims_policy" -> "Returns and claims policy". */
export function documentTitle(document: string): string {
  const words = document.replace(/\.md$/, "").replace(/_/g, " ").trim();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** Add newly found passages, each chunk once. */
export function addPassages(current: DocHit[], found: DocHit[]): DocHit[] {
  const seen = new Set(current.map((hit) => hit.chunk_id));
  return [...current, ...found.filter((hit) => !seen.has(hit.chunk_id))];
}

/**
 * The passages the answer cites, one Citation per [document, heading], in
 * the order they are first cited. A citation of a passage that was not found
 * gets no chip. The model sometimes writes [heading, document]: that counts.
 */
export function citedPassages(answer: string, hits: DocHit[]): Citation[] {
  const citations: Citation[] = [];
  const shown = new Set<string>();
  for (const match of answer.matchAll(CITATION)) {
    // The model sometimes writes [Source: document, heading].
    const [first, second] = [
      norm(match[1].replace(SOURCE_LABEL, "")),
      norm(match[2]),
    ];
    const passages = hits
      .filter((hit) => {
        const [document, heading] = [norm(hit.document), norm(hit.heading)];
        return (
          (document === first && heading === second) ||
          (document === second && heading === first)
        );
      })
      .sort((a, b) => a.chunk_index - b.chunk_index);
    if (passages.length === 0) continue;
    const key = `${passages[0].document}\n${passages[0].heading}`;
    if (shown.has(key)) continue;
    shown.add(key);
    citations.push({
      document: passages[0].document,
      heading: passages[0].heading,
      passages,
    });
  }
  return citations;
}
