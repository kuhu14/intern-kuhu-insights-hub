"""The search_docs tool (Week 10): passages from the policy and product documents.

The model calls search_docs(query) for questions about policies and products
(orders, credit, returns and claims, schemes, MRP, shelf life, field rules).
The app runs app/rag/search.py's search_docs with k = RAG_TOP_K (default 4)
and gives the model each passage's text with its citation, [document,
heading], to answer from, with the answer rules (ANSWER_RULES) next to them.
After the answer, app/services/doc_answer.py checks the rules were kept.

The app also searches with the user's own question and fuses the two lists
(merge_hits): the model sometimes rewords a question into a query that misses
a section ("Why an overdue invoice order is not accepted" missed Order
placement, which the user's question finds).

The documents are the same for every user, so there is no scope here: they
hold no sales figures. The SQL tool keeps all sales data scoped.

A tool never raises. An empty query goes back to the model as an error, so it
can try again. If the documents cannot be searched (Ollama or Postgres down),
the user gets a fixed apology instead of an answer the model made up.

A passage that looks like prompt injection (app/rag/injection.py) is
dropped before the model or the user sees it (Week 10, Task 9).

Only counts and times are logged, never the query or the passages.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any

from sqlalchemy.exc import SQLAlchemyError

from app.rag.embeddings import EmbeddingError
from app.rag.injection import injection_signs
from app.rag.search import DocHit, merge_hits
from app.services.doc_answer import NOT_FOUND

logger = logging.getLogger(__name__)

# search_docs with k already chosen: query -> hits, closest first.
DocSearcher = Callable[[str], list[DocHit]]

MAX_QUERY_CHARS = 300
UNAVAILABLE_REPLY = (
    "Sorry, I could not search the policy and product documents right now. "
    "Please try again in a minute."
)

# Sent to the model in Ollama's `tools` format.
SEARCH_DOCS_TOOL: dict[str, Any] = {
    "type": "function",
    "function": {
        "name": "search_docs",
        "description": (
            "Search Emami's policy and product documents (distributor trade "
            "policy, returns and claims policy, trade scheme calendar, product "
            "catalogue, field sales handbook) and get the most relevant "
            "passages back, each with its citation [document, heading]."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "query": {
                    "type": "string",
                    "description": "What to look for, in plain words, such as "
                    "the user's question or the part of it about a policy or "
                    "product",
                },
            },
            "required": ["query"],
        },
    },
}


@dataclass(frozen=True)
class DocOutcome:
    query: str
    for_model: dict[str, Any]  # sent back to the model
    hits: list[DocHit] = field(default_factory=list)
    ok: bool = True
    reply: str | None = None  # a finished answer (only when search failed)


def _query(arguments: dict[str, Any]) -> str:
    """The query; a model that names the argument differently still works."""
    value = arguments.get("query")
    if not isinstance(value, str) or not value.strip():
        value = next(
            (v for v in arguments.values() if isinstance(v, str) and v.strip()), ""
        )
    return " ".join(value.split())[:MAX_QUERY_CHARS]


# Sent with the passages: the answer rules again, next to the text they are
# about (Week 10, Task 5). A small model follows them better there than only
# at the top of a long system prompt.
ANSWER_RULES = (
    "Answer the question from these passages, and only what it asks. Read "
    "every passage: the answer may use other words than the question. After "
    "each fact, cite its passage as [document, heading], "
    "copied from its citation. Check every passage and give every reason or "
    "rule that applies, even when one of them alone would be enough: compare "
    "each amount and number of days in the question with the limits in the "
    "passages; amount_checks, when given, are worked out by the app and are "
    "correct. Only if no passage answers the question, say that you could not "
    "find it in the documents."
)
NO_PASSAGES = f"No passages were found. Say exactly: {NOT_FOUND}"

# Rs 40,000, Rs. 1,50,000, ₹2,10,000 (Indian or plain digit grouping).
AMOUNT = re.compile(r"(?:Rs\.?|₹)\s*(\d[\d,]*)", re.IGNORECASE)
MAX_AMOUNT_CHECKS = 12


def _amounts(text: str) -> list[tuple[str, int]]:
    """Each rupee amount once, in order: (as written, value)."""
    seen: dict[int, str] = {}
    for match in AMOUNT.finditer(text):
        value = int(match.group(1).replace(",", ""))
        seen.setdefault(value, match.group(0).rstrip(",").strip())  # "Rs 500,"
    return [(written, value) for value, written in seen.items()]


def amount_checks(question: str, hits: list[DocHit]) -> list[str]:
    """Each rupee amount in the question compared with those in the passages.

    llama3.1:8b misreads Indian digit grouping: in a live run it said Rs 40,000
    was above the Rs 50,000 minimum order. As in Week 9 (the query computes
    every number), the app does the comparing and the model is given the
    result, such as "Rs 40,000 (in the question) is less than Rs 50,000
    [distributor_trade_policy, Order placement]"."""
    asked = _amounts(question)
    checks: list[str] = []
    for written, value in asked:
        for hit in hits:
            for limit_written, limit in _amounts(hit.text):
                relation = (
                    "less than"
                    if value < limit
                    else "more than"
                    if value > limit
                    else "equal to"
                )
                line = (
                    f"{written} (in the question) is {relation} "
                    f"{limit_written} {hit.citation}"
                )
                if line not in checks:
                    checks.append(line)
    return checks[:MAX_AMOUNT_CHECKS]


def passages_for_model(hits: list[DocHit], question: str = "") -> dict[str, Any]:
    if not hits:
        return {"passages": [], "note": NO_PASSAGES}
    # The passages first, the rules last: with the rules first, ending on
    # the not-found sentence, the model answered "I could not find this"
    # even when the first passage had the answer (R06, R09 in eval run 1).
    result: dict[str, Any] = {
        "passages": [{"citation": hit.citation, "text": hit.text} for hit in hits],
    }
    checks = amount_checks(question, hits)
    if checks:
        result["amount_checks"] = checks
    result["rules"] = ANSWER_RULES
    return result


def run_search_docs(
    arguments: dict[str, Any], searcher: DocSearcher, question: str | None = None
) -> DocOutcome:
    """Search with the model's query, and with the user's question if given."""
    query = _query(arguments)
    if not query:
        return DocOutcome(
            query="",
            for_model={
                "error": "query is empty. Call search_docs again with the "
                "question, or the part of it about a policy or product."
            },
            ok=False,
        )
    started = perf_counter()
    try:
        results = [searcher(query)]
        asked = " ".join((question or "").split())[:MAX_QUERY_CHARS]
        if asked and asked.lower() != query.lower():
            results.append(searcher(asked))
    except (EmbeddingError, SQLAlchemyError) as error:
        logger.warning("doc_search status=error kind=%s", type(error).__name__)
        return DocOutcome(
            query=query,
            for_model={"error": "The documents could not be searched."},
            ok=False,
            reply=UNAVAILABLE_REPLY,
        )
    hits = merge_hits(results, k=max(len(r) for r in results))
    # Task 9: a passage that gives the assistant orders never reaches it.
    dropped = [hit for hit in hits if injection_signs(hit.text)]
    if dropped:
        hits = [hit for hit in hits if hit not in dropped]
        logger.warning("doc_search dropped=%d reason=injection", len(dropped))
    logger.info(
        "doc_search status=ok hits=%d duration_ms=%.0f",
        len(hits),
        (perf_counter() - started) * 1000,
    )
    for_model = passages_for_model(hits, asked or query)
    return DocOutcome(query=query, for_model=for_model, hits=hits)


def doc_result_data(query: str, hits: list[DocHit]) -> dict[str, Any]:
    """The doc_result SSE event: what was searched and every passage found."""
    return {"query": query, "hits": [hit.as_dict() for hit in hits]}
