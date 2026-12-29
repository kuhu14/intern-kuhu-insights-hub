"""Week 10 Task 3: try search_docs from the command line.

    python scripts/search_docs.py "What is the damage claim window?"
    python scripts/search_docs.py "Who approves a Rs 2 lakh claim?" --k 8
    python scripts/search_docs.py "..." --strategy fixed    # the fixed chunks
    python scripts/search_docs.py "..." --full              # whole chunk text
    python scripts/search_docs.py "..." --mode cosine       # cosine only, no keywords

Prints each hit's rank, score, document and heading, and the start of its
text. Needs the documents ingested (python scripts/ingest_docs.py).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Lets "python scripts/search_docs.py" find the app package.
BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.rag.chunking import STRATEGIES  # noqa: E402
from app.rag.embeddings import EmbeddingError  # noqa: E402
from app.rag.search import DEFAULT_K, MAX_K, search_docs  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query")
    parser.add_argument("--k", type=int, default=DEFAULT_K, help=f"1 to {MAX_K}")
    parser.add_argument("--strategy", choices=list(STRATEGIES), default="heading")
    parser.add_argument("--full", action="store_true", help="print the whole text")
    parser.add_argument("--mode", choices=["hybrid", "cosine"], default="hybrid")
    args = parser.parse_args(argv)

    try:
        hits = search_docs(args.query, args.k, strategy=args.strategy, mode=args.mode)
    except (ValueError, EmbeddingError) as error:
        print(error, file=sys.stderr)
        return 1
    if not hits:
        print("No chunks stored. Run: python scripts/ingest_docs.py")
        return 1
    for rank, hit in enumerate(hits, start=1):
        body = " ".join(hit.text.split())
        if not args.full and len(body) > 110:
            body = body[:110] + "..."
        print(f"{rank}. {hit.score:.3f}  {hit.citation}")
        print(f"   {body}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
