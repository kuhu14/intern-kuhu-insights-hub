"""search_docs: the document chunks closest in meaning to a question.

    hits = search_docs("What is the damage claim window?")       # k = 4
    hits[0].document, hits[0].heading   # returns_and_claims_policy, Damage in transit
    hits[0].score                       # cosine similarity, higher is closer
    hits[0].citation                    # [returns_and_claims_policy, Damage in transit]

The question is embedded with the same model as the chunks (EMBED_MODEL), then
pgvector orders the chunks by cosine distance (embedding <=> question), which
the HNSW index of migration 0009 serves. score = 1 - cosine distance, so 1.0
is the same direction and 0 is unrelated. Scores are only comparable between
results of the same model; they are not a probability.

Reads doc_chunks with the app's own login: readonly_app (used for the SQL the
model writes) cannot see the documents table.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any

from sqlalchemy import Connection, text

from app.rag.embeddings import Embedder, OllamaEmbedder, to_pgvector

DEFAULT_K = 4
MAX_K = 10  # Task 8 tries k = 2, 4 and 8

SEARCH = text(
    """
    SELECT chunk_id, doc_name, heading, chunk_index, text,
           1 - (embedding <=> CAST(:query AS vector)) AS score
    FROM doc_chunks
    WHERE strategy = :strategy
    ORDER BY embedding <=> CAST(:query AS vector), chunk_id
    LIMIT :k
    """
)


@dataclass(frozen=True)
class DocHit:
    chunk_id: int
    document: str
    heading: str
    chunk_index: int
    text: str
    score: float

    @property
    def citation(self) -> str:
        """How answers cite a chunk: [document, heading]."""
        return f"[{self.document}, {self.heading}]"

    def as_dict(self) -> dict[str, Any]:
        return {**asdict(self), "score": round(self.score, 4)}


@lru_cache(maxsize=1)
def default_embedder() -> Embedder:
    return OllamaEmbedder()


def search_docs(
    query: str,
    k: int = DEFAULT_K,
    *,
    embedder: Embedder | None = None,
    conn: Connection | None = None,
    strategy: str = "heading",
) -> list[DocHit]:
    """The k chunks nearest to `query` by cosine similarity, closest first.

    `embedder` and `conn` default to the real model and database; tests pass
    a fake embedder and a connection that is rolled back.
    """
    query = query.strip()
    if not query:
        raise ValueError("The search query is empty.")
    if not 1 <= k <= MAX_K:
        raise ValueError(f"k must be between 1 and {MAX_K}, not {k}.")

    vector = to_pgvector((embedder or default_embedder()).embed_query(query))
    params = {"query": vector, "strategy": strategy, "k": k}
    if conn is not None:
        return _run(conn, params)

    from app.db.session import engine

    with engine.begin() as own_conn:
        return _run(own_conn, params)


def _run(conn: Connection, params: dict[str, Any]) -> list[DocHit]:
    # With a WHERE clause the HNSW index may stop before it has k matching
    # rows; an iterative scan keeps looking (pgvector 0.8). SET LOCAL lasts
    # only until the end of this transaction.
    conn.execute(text("SET LOCAL hnsw.iterative_scan = strict_order"))
    rows = conn.execute(SEARCH, params).all()
    return [
        DocHit(
            chunk_id=row.chunk_id,
            document=row.doc_name,
            heading=row.heading,
            chunk_index=row.chunk_index,
            text=row.text,
            score=float(row.score),
        )
        for row in rows
    ]
