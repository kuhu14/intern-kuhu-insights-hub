"""Week 10, Task 2: storing chunks in doc_chunks without duplicates.

The embedding model is replaced by FakeEmbedder (no Ollama). Each test runs
in a transaction that is rolled back; it first empties doc_chunks inside that
transaction, so the real rows are back afterwards.
"""

import hashlib
import importlib.util
import shutil
from pathlib import Path

import pytest
from sqlalchemy import text

from app.config import settings
from app.rag.embeddings import EMBEDDING_DIM
from app.rag.ingest import ingest, read_chunks, table_counts


class FakeEmbedder:
    """Gives every text its own fixed vector and counts what it was asked."""

    model = "fake"

    def __init__(self) -> None:
        self.embedded: list[str] = []

    def embed_documents(self, texts):
        self.embedded.extend(texts)
        return [self._vector(t) for t in texts]

    def embed_query(self, text):
        return self._vector(text)

    @staticmethod
    def _vector(text):
        digest = hashlib.sha256(text.encode()).digest()
        return [(digest[i % 32] + 1) / 256 for i in range(EMBEDDING_DIM)]


@pytest.fixture
def conn(db_engine):
    with db_engine.connect() as connection:
        transaction = connection.begin()
        try:
            if (
                connection.scalar(text("SELECT to_regclass('public.doc_chunks')"))
                is None
            ):
                pytest.skip("No doc_chunks table. Run: python -m alembic upgrade head")
            connection.execute(text("DELETE FROM doc_chunks"))
            yield connection
        finally:
            transaction.rollback()


@pytest.fixture
def docs(tmp_path) -> Path:
    """A copy of the five documents that a test may change."""
    for f in settings.docs_dir.glob("*.md"):
        shutil.copy(f, tmp_path / f.name)
    return tmp_path


def test_ingest_stores_every_chunk_with_an_embedding(conn):
    _, chunks = read_chunks(settings.docs_dir)
    result = ingest(conn, chunks, FakeEmbedder(), "heading")
    assert result.added == len(chunks) >= 20
    assert table_counts(conn, "heading") == (len(chunks), 0)
    stored = conn.execute(
        text("SELECT DISTINCT doc_name FROM doc_chunks WHERE strategy = 'heading'")
    ).scalars()
    assert set(stored) == {c.doc_name for c in chunks}


def test_running_ingest_twice_gives_the_same_count_and_embeds_nothing_new(conn):
    _, chunks = read_chunks(settings.docs_dir)
    ingest(conn, chunks, FakeEmbedder(), "heading")
    again = FakeEmbedder()
    result = ingest(conn, chunks, again, "heading")
    assert again.embedded == []
    assert (result.added, result.updated, result.deleted) == (0, 0, 0)
    assert result.unchanged == len(chunks)
    assert table_counts(conn, "heading") == (len(chunks), 0)


def test_a_changed_section_is_updated_in_place(conn, docs):
    ingest(conn, read_chunks(docs)[1], FakeEmbedder(), "heading")
    policy = docs / "returns_and_claims_policy.md"
    policy.write_text(
        policy.read_text(encoding="utf-8").replace(
            "7 calendar days", "10 calendar days"
        ),
        encoding="utf-8",
    )
    _, chunks = read_chunks(docs)
    embedder = FakeEmbedder()
    result = ingest(conn, chunks, embedder, "heading")
    assert (result.added, result.updated, result.deleted) == (0, 1, 0)
    assert len(embedder.embedded) == 1 and "Damage in transit" in embedder.embedded[0]
    stored = conn.scalar(
        text("SELECT text FROM doc_chunks WHERE heading = 'Damage in transit'")
    )
    assert "10 calendar days" in stored
    assert table_counts(conn, "heading") == (len(chunks), 0)


def test_chunks_of_a_removed_document_are_deleted(conn, docs):
    (docs / "extra_notes.md").write_text(
        "# Extra Notes\n\n## Only section\n\nA sixth document.\n", encoding="utf-8"
    )
    with_extra = ingest(conn, read_chunks(docs)[1], FakeEmbedder(), "heading")
    (docs / "extra_notes.md").unlink()
    _, chunks = read_chunks(docs)
    result = ingest(conn, chunks, FakeEmbedder(), "heading")
    assert result.deleted == 1
    assert with_extra.chunks == len(chunks) + 1
    assert (
        conn.scalar(
            text("SELECT count(*) FROM doc_chunks WHERE doc_name = 'extra_notes'")
        )
        == 0
    )


def test_heading_and_fixed_chunks_are_kept_apart(conn):
    _, by_heading = read_chunks(settings.docs_dir, "heading")
    _, fixed = read_chunks(settings.docs_dir, "fixed")
    ingest(conn, by_heading, FakeEmbedder(), "heading")
    ingest(conn, fixed, FakeEmbedder(), "fixed")
    # Ingesting one strategy never deletes the other's rows.
    ingest(conn, by_heading, FakeEmbedder(), "heading")
    assert table_counts(conn, "heading") == (len(by_heading), 0)
    assert table_counts(conn, "fixed") == (len(fixed), 0)


def test_two_sections_with_the_same_heading_are_refused(conn, docs):
    (docs / "twice.md").write_text(
        "# Twice\n\n## Same\n\nOne.\n\n## Same\n\nTwo.\n", encoding="utf-8"
    )
    with pytest.raises(ValueError, match="two sections"):
        ingest(conn, read_chunks(docs)[1], FakeEmbedder(), "heading")


def test_the_script_dry_run_lists_chunks_without_a_database(capsys):
    path = Path(__file__).resolve().parents[1] / "scripts" / "ingest_docs.py"
    spec = importlib.util.spec_from_file_location("ingest_docs", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    assert script.main(["--dry-run"]) == 0
    output = capsys.readouterr().out
    assert output.startswith("5 files, ")
    assert "returns_and_claims_policy" in output and "Damage in transit" in output
