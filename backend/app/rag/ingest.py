"""Store document chunks in doc_chunks, so that running it again changes nothing.

For one strategy ('heading' or 'fixed'), in one transaction:

  1. cut every .md file in the folder into chunks;
  2. compare each chunk's content_hash with the row already stored under the
     same (strategy, doc_name, heading, chunk_index);
  3. embed only the new and changed chunks, and upsert them (INSERT ... ON
     CONFLICT DO UPDATE on that key, the unique constraint of migration 0009);
  4. delete rows of this strategy that no file produces any more (a section
     or a whole file was removed).

A second run with the same files finds every hash unchanged: nothing is
embedded, inserted or deleted, and the row count stays the same.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import Connection, text

from app.rag.chunking import STRATEGIES, Chunk
from app.rag.embeddings import Embedder, to_pgvector

Key = tuple[str, str, int]  # (doc_name, heading, chunk_index)


@dataclass(frozen=True)
class IngestResult:
    files: int
    chunks: int
    added: int
    updated: int
    unchanged: int
    deleted: int


def read_chunks(docs_dir: Path, strategy: str = "heading") -> tuple[int, list[Chunk]]:
    """Return the number of files and their chunks, files in name order."""
    if strategy not in STRATEGIES:
        raise ValueError(
            f"Unknown strategy {strategy!r}; use one of {list(STRATEGIES)}"
        )
    files = sorted(docs_dir.glob("*.md"))
    if not files:
        raise FileNotFoundError(f"No .md files in {docs_dir}")
    split = STRATEGIES[strategy]
    chunks = [c for f in files for c in split(f.stem, f.read_text(encoding="utf-8"))]
    return len(files), chunks


def _key(chunk: Chunk) -> Key:
    return (chunk.doc_name, chunk.heading, chunk.chunk_index)


def _check_unique(chunks: Iterable[Chunk]) -> None:
    seen: set[Key] = set()
    for chunk in chunks:
        if _key(chunk) in seen:
            raise ValueError(
                f"{chunk.doc_name} has two sections called {chunk.heading!r}; "
                "headings must be unique within a document."
            )
        seen.add(_key(chunk))


UPSERT = text(
    """
    INSERT INTO doc_chunks
        (strategy, doc_name, heading, chunk_index, text, token_count,
         embedding, content_hash)
    VALUES
        (:strategy, :doc_name, :heading, :chunk_index, :text, :token_count,
         CAST(:embedding AS vector), :content_hash)
    ON CONFLICT (strategy, doc_name, heading, chunk_index) DO UPDATE SET
        text = EXCLUDED.text,
        token_count = EXCLUDED.token_count,
        embedding = EXCLUDED.embedding,
        content_hash = EXCLUDED.content_hash,
        updated_at = now()
    """
)


def ingest(
    conn: Connection, chunks: list[Chunk], embedder: Embedder, strategy: str
) -> IngestResult:
    """Make the strategy's rows match `chunks`. The caller commits."""
    _check_unique(chunks)
    stored: dict[Key, str] = {
        (doc, heading, index): digest
        for doc, heading, index, digest in conn.execute(
            text(
                "SELECT doc_name, heading, chunk_index, content_hash "
                "FROM doc_chunks WHERE strategy = :strategy"
            ),
            {"strategy": strategy},
        )
    }
    to_embed = [c for c in chunks if stored.get(_key(c)) != c.content_hash]
    vectors = embedder.embed_documents([c.embed_text for c in to_embed])
    for chunk, vector in zip(to_embed, vectors, strict=True):
        conn.execute(
            UPSERT,
            {
                "strategy": strategy,
                "doc_name": chunk.doc_name,
                "heading": chunk.heading,
                "chunk_index": chunk.chunk_index,
                "text": chunk.text,
                "token_count": chunk.token_count,
                "embedding": to_pgvector(vector),
                "content_hash": chunk.content_hash,
            },
        )

    wanted = {_key(c) for c in chunks}
    gone = [key for key in stored if key not in wanted]
    for doc, heading, index in gone:
        conn.execute(
            text(
                "DELETE FROM doc_chunks WHERE strategy = :strategy AND doc_name = :doc "
                "AND heading = :heading AND chunk_index = :index"
            ),
            {"strategy": strategy, "doc": doc, "heading": heading, "index": index},
        )

    added = sum(1 for c in to_embed if _key(c) not in stored)
    return IngestResult(
        files=len({c.doc_name for c in chunks}),
        chunks=len(chunks),
        added=added,
        updated=len(to_embed) - added,
        unchanged=len(chunks) - len(to_embed),
        deleted=len(gone),
    )


def table_counts(conn: Connection, strategy: str) -> tuple[int, int]:
    """(rows, rows without an embedding) stored for the strategy."""
    rows, missing = conn.execute(
        text(
            "SELECT count(*), count(*) FILTER (WHERE embedding IS NULL) "
            "FROM doc_chunks WHERE strategy = :strategy"
        ),
        {"strategy": strategy},
    ).one()
    return rows, missing
