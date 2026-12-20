"""Week 10, Task 1: the doc_chunks table (migration 0009) and pgvector.

Needs Postgres with the vector extension (created once by the superuser) and
"alembic upgrade head"; skipped otherwise. Every test that writes rolls back,
so the real table is left as it was.
"""

import importlib.util
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

MIGRATION = (
    Path(__file__).resolve().parents[1] / "alembic" / "versions" / "0009_doc_chunks.py"
)


def load_migration():
    spec = importlib.util.spec_from_file_location("migration_0009", MIGRATION)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DIM = load_migration().EMBEDDING_DIM


def vector(*values: float) -> str:
    """A pgvector literal of DIM numbers: the given ones, then zeros."""
    numbers = list(values) + [0.0] * (DIM - len(values))
    return "[" + ",".join(str(n) for n in numbers) + "]"


INSERT = text(
    "INSERT INTO doc_chunks (strategy, doc_name, heading, chunk_index, text, "
    "token_count, embedding, content_hash) VALUES (:strategy, :doc, :heading, "
    ":index, :text, :tokens, CAST(:embedding AS vector), :hash)"
)


def chunk(doc="test_doc.md", heading="Test heading", index=0, embedding=None, **extra):
    row = {
        "strategy": "heading",
        "doc": doc,
        "heading": heading,
        "index": index,
        "text": "Some text.",
        "tokens": 3,
        "embedding": embedding or vector(1.0),
        "hash": "0" * 64,
    }
    row.update(extra)
    return row


@pytest.fixture(scope="module")
def chunks_engine(db_engine):
    with db_engine.connect() as conn:
        if not conn.scalar(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")):
            pytest.skip(
                "pgvector is not installed in this database. As postgres run: "
                "CREATE EXTENSION vector; then: python -m alembic upgrade head"
            )
        if conn.scalar(text("SELECT to_regclass('public.doc_chunks')")) is None:
            pytest.skip("No doc_chunks table. Run: python -m alembic upgrade head")
    return db_engine


@pytest.fixture
def conn(chunks_engine):
    """A connection whose changes are always rolled back."""
    with chunks_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def test_the_table_has_the_assignment_columns(conn):
    rows = conn.execute(
        text(
            "SELECT a.attname, format_type(a.atttypid, a.atttypmod), a.attnotnull "
            "FROM pg_attribute a WHERE a.attrelid = 'doc_chunks'::regclass "
            "AND a.attnum > 0 AND NOT a.attisdropped"
        )
    ).all()
    columns = {name: (kind, not_null) for name, kind, not_null in rows}
    for name in ("chunk_id", "doc_name", "heading", "text", "token_count", "embedding"):
        assert name in columns
    assert columns["embedding"] == (f"vector({DIM})", True)
    assert columns["chunk_id"][0] == "bigint"


def test_embeddings_have_a_cosine_hnsw_index(conn):
    definition = conn.scalar(
        text(
            "SELECT indexdef FROM pg_indexes "
            "WHERE tablename = 'doc_chunks' AND indexname = 'ix_doc_chunks_embedding'"
        )
    )
    assert definition is not None
    assert "USING hnsw" in definition
    assert "vector_cosine_ops" in definition


def test_a_chunk_without_an_embedding_is_refused(conn):
    row = chunk()
    with pytest.raises(IntegrityError):
        conn.execute(
            text(
                "INSERT INTO doc_chunks (doc_name, heading, text, token_count, "
                "content_hash) VALUES (:doc, :heading, :text, :tokens, :hash)"
            ),
            row,
        )


def test_an_embedding_of_the_wrong_size_is_refused(conn):
    with pytest.raises(DBAPIError):
        conn.execute(INSERT, chunk(embedding="[1,2,3]"))


def test_the_same_chunk_cannot_be_stored_twice(conn):
    conn.execute(INSERT, chunk())
    with pytest.raises(IntegrityError):
        conn.execute(INSERT, chunk())


def test_upsert_keeps_one_row_and_takes_the_new_text(conn):
    upsert = text(
        INSERT.text + " ON CONFLICT (strategy, doc_name, heading, chunk_index) "
        "DO UPDATE SET text = EXCLUDED.text, embedding = EXCLUDED.embedding"
    )
    conn.execute(upsert, chunk(text="Old text."))
    conn.execute(upsert, chunk(text="New text."))
    rows = conn.execute(
        text("SELECT text FROM doc_chunks WHERE doc_name = 'test_doc.md'")
    ).all()
    assert rows == [("New text.",)]


def test_parts_of_a_long_section_are_separate_chunks(conn):
    conn.execute(INSERT, chunk(index=0))
    conn.execute(INSERT, chunk(index=1))
    count = conn.scalar(
        text("SELECT COUNT(*) FROM doc_chunks WHERE doc_name = 'test_doc.md'")
    )
    assert count == 2


@pytest.mark.parametrize(
    "bad",
    [
        {"strategy": "words"},
        {"tokens": 0},
        {"index": -1},
    ],
)
def test_invalid_values_are_refused(conn, bad):
    with pytest.raises(IntegrityError):
        conn.execute(INSERT, chunk(**bad))


def test_nearest_chunk_by_cosine_distance_comes_first(conn):
    conn.execute(INSERT, chunk(heading="Returns", embedding=vector(1.0, 0.0)))
    conn.execute(INSERT, chunk(heading="Credit", embedding=vector(0.0, 1.0)))
    conn.execute(INSERT, chunk(heading="Mixed", embedding=vector(1.0, 1.0)))
    rows = conn.execute(
        text(
            "SELECT heading, 1 - (embedding <=> CAST(:query AS vector)) AS score "
            "FROM doc_chunks WHERE doc_name = 'test_doc.md' "
            "ORDER BY embedding <=> CAST(:query AS vector)"
        ),
        {"query": vector(0.9, 0.1)},
    ).all()
    assert [heading for heading, _ in rows] == ["Returns", "Mixed", "Credit"]
    assert rows[0].score > rows[1].score > rows[2].score


def test_readonly_app_cannot_read_the_documents(readonly_db_engine, chunks_engine):
    with readonly_db_engine.connect() as connection:
        with pytest.raises(DBAPIError, match="permission denied"):
            connection.execute(text("SELECT COUNT(*) FROM doc_chunks"))
