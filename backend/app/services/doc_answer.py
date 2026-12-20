"""Answer rules for the documents (Week 10, Task 5), checked after the answer.

The prompt tells the model to answer only from the retrieved passages, to
cite each fact as [document, heading], and to say exactly "I could not find
this in the documents." when the passages do not answer. llama3.1:8b mostly
does, but not always: it can leave out the citation, write a citation that is
not one of the passages, or say "the documents do not mention..." in its own
words. check_doc_answer() looks at the finished answer and returns a line to
add to it, or None:

- the answer already says "I could not find this in the documents": nothing;
- it says so in other words and cites nothing: the exact sentence is added,
  so the user (and the Task 7 evaluation) always sees the same words;
- it cites nothing: "Sources: [...]" is added with the passages it was
  written from: those that share the most words and numbers with it;
- it cites something that is not one of the passages found: a note says so,
  so the user does not trust a made-up source.

The answer is streamed to the user as it is written, so a line is added at
the end; nothing already sent is taken back.

Why there is no score cut-off for "nothing relevant": the cosine score does
not separate the two. "How fast should a rep sync the app" (answered by the
field sales handbook) scores 0.553, below "Who is the CEO of Emami?" (0.604,
not in any document). So the model reads the passages and decides.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from app.rag.search import DocHit

NOT_FOUND = "I could not find this in the documents."
MAX_SOURCES = 3

# [document, heading]: the document part has no comma; the heading may have
# brackets of its own, such as "Summer cooling scheme (April to June 2026)".
CITATION = re.compile(r"\[([^\[\],]+),\s*([^\[\]]+)\]")
# The model sometimes writes [Source: document, heading].
SOURCE_LABEL = re.compile(r"^\s*(?:sources?|citation)\s*:\s*", re.IGNORECASE)

# "Not found" in the model's own words.
ABSTAINS = re.compile(
    r"could(?: not|n't) find|can(?:not|'t) find|unable to find|no information"
    r"|not (?:mentioned|specified|stated|covered|found)"
    r"|not (?:available|provided|given) in the (?:documents|passages)"
    r"|(?:do|does|did)(?: not|n't) (?:mention|say|specify|cover|contain|provide|include)",
    re.IGNORECASE,
)

STOP_WORDS = frozenset(
    """
    about above after also and any are been before being both but can could
    does each for from have into its more must not only other per should such
    than that the their them then there these they this those through under
    until when where which while will with within without would your you
    what how why who whom whose shall may might yes
    """.split()
)
WORD = re.compile(r"\d[\d,]*(?:\.\d+)?|[a-z]{4,}")


def _norm(value: str) -> str:
    """Case, spaces, underscores and a .md ending do not matter."""
    value = value.strip().lower().removesuffix(".md")
    return " ".join(value.replace("_", " ").split())


def _key(document: str, heading: str) -> tuple[str, str]:
    return _norm(document), _norm(heading)


def cited(answer: str, hits: Sequence[DocHit]) -> tuple[list[str], list[str]]:
    """The answer's citations: (those of passages found, those of none).

    The model sometimes writes [heading, document]: that counts too. A bracket
    counts as a citation if its first part names one of the
    documents found or looks like a document name (has an underscore)."""
    found = {_key(h.document, h.heading) for h in hits}
    documents = {_norm(h.document) for h in hits}
    good: list[str] = []
    bad: list[str] = []
    for match in CITATION.finditer(answer):
        document, heading = SOURCE_LABEL.sub("", match.group(1)), match.group(2)
        if _norm(heading) in documents:  # [Credit terms, distributor_trade_policy]
            document, heading = heading, document
        if _norm(document) not in documents and "_" not in document:
            continue
        target = good if _key(document, heading) in found else bad
        if match.group(0) not in target:
            target.append(match.group(0))
    return good, bad


def _words(text: str) -> set[str]:
    words = set()
    for word in WORD.findall(text.lower()):
        if word[0].isdigit():
            words.add(word.replace(",", ""))  # Rs 1,50,000 and 150000 match
        elif word not in STOP_WORDS:
            words.add(word)
    return words


def supporting_hits(answer: str, hits: Sequence[DocHit]) -> list[DocHit]:
    """The passages the answer was most likely written from.

    Each passage scores 2 for every number and 1 for every word it shares
    with the answer. The best one is kept if it scores at least 3, with any
    other that scores at least half as much (at most MAX_SOURCES)."""
    in_answer = _words(answer)
    scored = []
    for hit in hits:
        shared = in_answer & _words(hit.text)
        score = sum(2 if w[0].isdigit() else 1 for w in shared)
        scored.append((score, hit))
    scored.sort(key=lambda pair: -pair[0])  # stable: search order breaks ties
    if not scored or scored[0][0] < 3:
        return []
    best = scored[0][0]
    unique: dict[str, DocHit] = {}
    for score, hit in scored:
        if score * 2 >= best and hit.citation not in unique:
            unique[hit.citation] = hit
    return list(unique.values())[:MAX_SOURCES]


def check_doc_answer(answer: str, hits: Sequence[DocHit]) -> str | None:
    """A line to add to an answer written after search_docs, or None."""
    if NOT_FOUND.lower().rstrip(".") in answer.lower():
        return None
    good, bad = cited(answer, hits)
    lines = []
    if not good:
        if not hits or ABSTAINS.search(answer):
            return f"\n\n{NOT_FOUND}"
        sources = supporting_hits(answer, hits)
        if sources:
            lines.append("Sources: " + " ".join(h.citation for h in sources))
    if bad:
        lines.append("Note: no passage that was found matches " + ", ".join(bad) + ".")
    return "\n\n" + "\n\n".join(lines) if lines else None
