"""search_docs: the document chunks closest to a question.

    hits = search_docs("What is the damage claim window?")       # k = 4
    hits[0].document, hits[0].heading   # returns_and_claims_policy, Damage in transit
    hits[0].score                       # cosine similarity, higher is closer
    hits[0].citation                    # [returns_and_claims_policy, Damage in transit]

The question is embedded with the same model as the chunks (EMBED_MODEL), and
pgvector finds the nearest chunks by cosine distance (embedding <=> question),
which the HNSW index of migration 0009 serves. score = 1 - cosine distance,
so 1.0 is the same direction and 0 is unrelated. Scores are only comparable
between results of the same model; they are not a probability.

Two ways to order the chunks (`mode`):

  cosine  by cosine similarity alone.
  hybrid  (default) cosine similarity and a keyword match together, by
          reciprocal rank fusion: each chunk gets 1 / (60 + its rank) from
          each list, and the sums are ordered. The keyword list is Postgres
          full-text search over heading and text, matching any of the
          question's words (stemmed, without stop words).

Why hybrid (Week 10, Task 4): the small embedding model does not connect "an
invoice 50 days overdue" with the Credit terms section ("more than 45 days
overdue ... credit hold"): for "Why can a distributor not place an order?" it
ranked that section 6th. The keyword "overdue" finds it. On 17 test questions,
every expected section was in the top 4 for 14 with cosine and 16 with hybrid.
The returned score is the cosine similarity in both modes.

Reads doc_chunks with the app's own login: readonly_app (used for the SQL the
model writes) cannot see the documents table.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from functools import lru_cache
from typing import Any, Literal

from sqlalchemy import Connection, text

from app.rag.embeddings import Embedder, OllamaEmbedder, to_pgvector

DEFAULT_K = 4
MAX_K = 10  # Task 8 tries k = 2, 4 and 8
RRF_K = 60  # the usual constant of reciprocal rank fusion
CANDIDATES = 20  # chunks taken from each list before they are fused

Mode = Literal["hybrid", "cosine"]

COSINE = text(
    """
    SELECT chunk_id, doc_name, heading, chunk_index, text,
           1 - (embedding <=> CAST(:query AS vector)) AS score
    FROM doc_chunks
    WHERE strategy = :strategy
    ORDER BY embedding <=> CAST(:query AS vector), chunk_id
    LIMIT :k
    """
)

# The keyword query matches any word: plainto_tsquery joins the words with &
# (all of them), which is turned into | (any of them).
HYBRID = text(
    """
    WITH by_meaning AS (
        SELECT chunk_id,
               1 - (embedding <=> CAST(:query AS vector)) AS score,
               row_number() OVER (
                   ORDER BY embedding <=> CAST(:query AS vector), chunk_id
               ) AS rank
        FROM doc_chunks
        WHERE strategy = :strategy
        ORDER BY embedding <=> CAST(:query AS vector), chunk_id
        LIMIT :candidates
    ),
    words AS (
        SELECT replace(plainto_tsquery('english', :words)::text, '&', '|')::tsquery
            AS query
    ),
    by_words AS (
        SELECT chunk_id,
               row_number() OVER (ORDER BY ts_rank(document, words.query) DESC, chunk_id)
                   AS rank
        FROM (
            SELECT chunk_id, to_tsvector('english', heading || ' ' || text) AS document
            FROM doc_chunks
            WHERE strategy = :strategy
        ) AS chunks, words
        WHERE document @@ words.query
        ORDER BY rank
        LIMIT :candidates
    ),
    fused AS (
        SELECT chunk_id,
               coalesce(1.0 / (:rrf_k + by_meaning.rank), 0)
                   + coalesce(1.0 / (:rrf_k + by_words.rank), 0) AS fused
        FROM by_meaning FULL JOIN by_words USING (chunk_id)
    )
    SELECT c.chunk_id, c.doc_name, c.heading, c.chunk_index, c.text,
           1 - (c.embedding <=> CAST(:query AS vector)) AS score
    FROM fused JOIN doc_chunks AS c USING (chunk_id)
    ORDER BY fused.fused DESC, score DESC, c.chunk_id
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
    mode: Mode = "hybrid",
) -> list[DocHit]:
    """The k chunks closest to `query`, best first (see `mode` above).

    `embedder` and `conn` default to the real model and database; tests pass
    a fake embedder and a connection that is rolled back.
    """
    query = query.strip()
    if not query:
        raise ValueError("The search query is empty.")
    if not 1 <= k <= MAX_K:
        raise ValueError(f"k must be between 1 and {MAX_K}, not {k}.")
    if mode not in ("hybrid", "cosine"):
        raise ValueError(f"mode must be hybrid or cosine, not {mode!r}.")

    vector = to_pgvector((embedder or default_embedder()).embed_query(query))
    params = {
        "query": vector,
        "words": query,
        "strategy": strategy,
        "k": k,
        "candidates": max(CANDIDATES, k),
        "rrf_k": RRF_K,
    }
    statement = HYBRID if mode == "hybrid" else COSINE
    if conn is not None:
        return _run(conn, statement, params)

    from app.db.session import engine

    with engine.begin() as own_conn:
        return _run(own_conn, statement, params)


def _run(conn: Connection, statement: Any, params: dict[str, Any]) -> list[DocHit]:
    # With a WHERE clause the HNSW index may stop before it has enough matching
    # rows; an iterative scan keeps looking (pgvector 0.8). SET LOCAL lasts
    # only until the end of this transaction.
    conn.execute(text("SET LOCAL hnsw.iterative_scan = strict_order"))
    rows = conn.execute(statement, params).all()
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


def merge_hits(results: list[list[DocHit]], k: int) -> list[DocHit]:
    """Fuse the hits of several searches (reciprocal rank fusion), best k first.

    The chat searches with the model's query and with the user's own question:
    the model sometimes rewords a question into a query that misses a section.
    """
    fused: dict[int, float] = {}
    best: dict[int, DocHit] = {}
    for hits in results:
        for rank, hit in enumerate(hits, start=1):
            fused[hit.chunk_id] = fused.get(hit.chunk_id, 0.0) + 1 / (RRF_K + rank)
            if hit.chunk_id not in best or hit.score > best[hit.chunk_id].score:
                best[hit.chunk_id] = hit
    order = sorted(fused, key=lambda cid: (-fused[cid], -best[cid].score, cid))
    return [best[cid] for cid in order[:k]]
