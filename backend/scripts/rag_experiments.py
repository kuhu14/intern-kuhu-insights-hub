"""Week 10 Task 8: retrieval experiments, heading vs fixed-300 chunking at
k = 2, 4 and 8, on the 23 answerable questions of the evaluation set.

    python scripts/rag_experiments.py            # print the table
    python scripts/rag_experiments.py --write    # and put it in docs/week10-rag-report.md

Both chunkings must be ingested first:

    python scripts/ingest_docs.py                    # heading (42 chunks)
    python scripts/ingest_docs.py --strategy fixed   # fixed-300 (12 chunks)

Each question is searched as the app searches (search_docs, hybrid), and
graded as scripts/eval_rag.py grades retrieval: the source document in the
top k, every expected section in the top k (a fixed chunk counts for a
section when it holds the section's first words), and for the multi-hop
questions R21 to R23 every section. "Context" is the average number of
tokens the k passages give the model: what a larger k or larger chunks cost.

Answer accuracy for a setting comes from a full eval run with the same
setting, such as `python scripts/eval_rag.py --strategy fixed --k 4`.
No model is called here, only the embedding model: about a minute.
"""

from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from scripts.eval_rag import (  # noqa: E402
    grade_retrieval,
    load_questions,
    make_searcher,
    pct,
)

REPORT_FILE = REPO / "docs" / "week10-rag-report.md"
TABLE_START = "<!-- retrieval:start -->"
TABLE_END = "<!-- retrieval:end -->"
STRATEGIES = ("heading", "fixed")
KS = (2, 4, 8)


@dataclass
class Result:
    strategy: str
    k: int
    chunks: int
    hit: str
    sections: str
    multi_hop: str
    context: int
    misses: list[str]


def run(strategy: str, k: int, questions, chunks: int) -> Result:
    from app.rag.chunking import count_tokens

    searcher = make_searcher(k, strategy, "hybrid")
    rows = []
    tokens = []
    for question in questions:
        hits = [hit.as_dict() for hit in searcher(question.text)]
        rows.append((question, grade_retrieval(question, hits)))
        tokens.append(sum(count_tokens(h["text"]) for h in hits))
    multi = [r for q, r in rows if q.kind == "multi_hop"]
    return Result(
        strategy=strategy,
        k=k,
        chunks=chunks,
        hit=pct(sum(r.hit for _, r in rows), len(rows)),
        sections=pct(sum(r.all_sections for _, r in rows), len(rows)),
        multi_hop=pct(sum(r.all_sections for r in multi), len(multi)),
        context=round(sum(tokens) / len(tokens)),
        misses=[q.qid for q, r in rows if not r.all_sections],
    )


def chunk_counts() -> dict[str, int]:
    from sqlalchemy import text

    from app.db.session import engine

    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT strategy, count(*) FROM doc_chunks GROUP BY strategy")
        ).all()
    return {strategy: count for strategy, count in rows}


def table(results: list[Result]) -> str:
    lines = [
        "| Chunking | Chunks | k | Hit rate (document) | Every section | "
        "Multi-hop, every section | Context (tokens) | Sections missed |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in results:
        lines.append(
            f"| {r.strategy} | {r.chunks} | {r.k} | {r.hit} | {r.sections} | "
            f"{r.multi_hop} | {r.context} | {', '.join(r.misses) or 'none'} |"
        )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--write", action="store_true", help=f"put the table in {REPORT_FILE.name}"
    )
    args = parser.parse_args()
    logging.disable(logging.INFO)

    counts = chunk_counts()
    missing = [s for s in STRATEGIES if not counts.get(s)]
    if missing:
        raise SystemExit(
            f"No {', '.join(missing)} chunks: run scripts/ingest_docs.py "
            "--strategy " + missing[0]
        )
    questions = [q for q in load_questions() if q.answerable]
    results = [run(s, k, questions, counts[s]) for s in STRATEGIES for k in KS]
    output = table(results)
    print(output)
    if args.write:
        report = REPORT_FILE.read_text(encoding="utf-8")
        start = report.index(TABLE_START) + len(TABLE_START)
        end = report.index(TABLE_END)
        report = report[:start] + "\n" + output + "\n" + report[end:]
        with REPORT_FILE.open("w", encoding="utf-8", newline="\n") as file:
            file.write(report)
        print(f"Table written to {REPORT_FILE.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
