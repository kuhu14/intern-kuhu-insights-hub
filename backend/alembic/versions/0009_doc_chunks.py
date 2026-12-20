"""doc_chunks: the policy and product documents, cut into chunks, with embeddings

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-18

Week 10, Task 1 (the assignment calls it "0004_doc_chunks"; this project's
migrations already run to 0008, so it is 0009). One row per chunk of a document:

- doc_name, heading: where the chunk comes from, used in citations
  [document, heading].
- chunk_index: 0 for a whole section; 0, 1, 2... when a long section (over about
  300 tokens) is split into parts.
- strategy: how the documents were cut: 'heading' (one chunk per section, the
  default) or 'fixed' (every 300 tokens), so the chunking experiment can keep
  both sets side by side and search one of them.
- text, token_count: the chunk itself and its size.
- embedding: vector(384), from the local sentence-transformers model. Never NULL:
  a chunk without an embedding could never be found.
- content_hash: a hash of the text, so re-running the ingest script skips
  chunks that did not change instead of embedding them again.

Re-running ingestion must not create duplicates: one chunk per (strategy,
doc_name, heading, chunk_index), enforced by a unique constraint that the ingest
script upserts on (INSERT ... ON CONFLICT ... DO UPDATE).

search_docs ranks chunks by cosine distance (embedding <=> query), so the index
is HNSW with vector_cosine_ops.

pgvector is not a "trusted" extension, so a superuser must create it once
(see the README); this migration then only checks that it is there.
readonly_app (migration 0007) gets no grant here: the SQL the model writes
cannot read the documents table.
"""

from collections.abc import Sequence

from sqlalchemy import text

from alembic import context, op

# revision identifiers, used by Alembic.
revision: str = "0009"
down_revision: str | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# Size of one embedding. 384 for all-MiniLM-L6-v2 and bge-small-en-v1.5; it must
# match the model the ingest script uses (1024 for Voyage voyage-3.5).
EMBEDDING_DIM = 384


def upgrade() -> None:
    # Check first, for a clear message instead of 'type "vector" does not exist'.
    # (Skipped with --sql, which only prints the SQL and has no database.)
    if not context.is_offline_mode() and not op.get_bind().scalar(
        text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
    ):
        raise RuntimeError(
            "The pgvector extension is not installed in this database. As the "
            "postgres superuser run: CREATE EXTENSION vector; then run "
            "'python -m alembic upgrade head' again (see the README, Week 10)."
        )

    op.execute(
        f"""
        CREATE TABLE doc_chunks (
            chunk_id     bigint GENERATED ALWAYS AS IDENTITY,
            strategy     varchar(10) NOT NULL DEFAULT 'heading',
            doc_name     varchar(200) NOT NULL,
            heading      varchar(300) NOT NULL,
            chunk_index  integer NOT NULL DEFAULT 0,
            text         text NOT NULL,
            token_count  integer NOT NULL,
            embedding    vector({EMBEDDING_DIM}) NOT NULL,
            content_hash char(64) NOT NULL,
            updated_at   timestamptz NOT NULL DEFAULT now(),
            CONSTRAINT pk_doc_chunks PRIMARY KEY (chunk_id),
            CONSTRAINT uq_doc_chunks_strategy_doc_heading_index
                UNIQUE (strategy, doc_name, heading, chunk_index),
            CONSTRAINT ck_doc_chunks_strategy_valid
                CHECK (strategy IN ('heading', 'fixed')),
            CONSTRAINT ck_doc_chunks_token_count_positive CHECK (token_count > 0),
            CONSTRAINT ck_doc_chunks_chunk_index_not_negative CHECK (chunk_index >= 0)
        )
        """
    )
    # Nearest chunks by cosine distance (embedding <=> query).
    op.execute(
        "CREATE INDEX ix_doc_chunks_embedding ON doc_chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS doc_chunks")
    # The vector extension is left in place: it was created by the superuser,
    # and dropping it is not needed to undo this table.
