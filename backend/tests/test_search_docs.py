"""Week 10, Task 3: search_docs (cosine similarity over doc_chunks).

The embedding model is replaced by a fake (no Ollama). Each test runs in a
transaction that is rolled back; it empties doc_chunks inside it and stores
chunks whose vectors it chooses, so the expected order is known exactly.
"""

import importlib.util
import math
from pathlib import Path

import pytest
from sqlalchemy import text

from app.rag.embeddings import EMBEDDING_DIM, to_pgvector
from app.rag.search import MAX_K, DocHit, merge_hits, search_docs


def unit(*values: float) -> list[float]:
    """A vector of EMBEDDING_DIM numbers (given ones, then zeros), length 1."""
    vector = list(values) + [0.0] * (EMBEDDING_DIM - len(values))
    length = math.sqrt(sum(x * x for x in vector))
    return [x / length for x in vector]


class FakeEmbedder:
    """embed_query returns the vector set for that question."""

    model = "fake"

    def __init__(self, queries: dict[str, list[float]] | None = None) -> None:
        self.queries = queries or {}
        self.asked: list[str] = []

    def embed_query(self, text):
        self.asked.append(text)
        return self.queries[text]

    def embed_documents(self, texts):
        raise AssertionError("search never embeds documents")


# Three sections, pointing in different directions.
CHUNKS = [
    ("returns_and_claims_policy", "Damage in transit", unit(1, 0, 0)),
    ("returns_and_claims_policy", "Settlement timelines", unit(1, 1, 0)),
    ("product_catalogue", "Zandu", unit(0, 0, 1)),
]
INSERT = text(
    "INSERT INTO doc_chunks (strategy, doc_name, heading, chunk_index, text, "
    "token_count, embedding, content_hash) VALUES (:strategy, :doc, :heading, 0, "
    ":text, 5, CAST(:embedding AS vector), :hash)"
)


def store(conn, doc, heading, vector, strategy="heading"):
    conn.execute(
        INSERT,
        {
            "strategy": strategy,
            "doc": doc,
            "heading": heading,
            "text": f"Text of {heading}.",
            "embedding": to_pgvector(vector),
            "hash": "0" * 64,
        },
    )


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
            yield connection
        finally:
            transaction.rollback()


@pytest.fixture
def three(conn):
    """doc_chunks holding only CHUNKS (inside the rolled-back transaction)."""
    conn.execute(text("DELETE FROM doc_chunks"))
    for doc, heading, vector in CHUNKS:
        store(conn, doc, heading, vector)
    return conn


def test_returns_text_document_heading_and_score_closest_first(three):
    fake = FakeEmbedder({"damage window": unit(1, 0.1, 0)})
    hits = search_docs("damage window", embedder=fake, conn=three)
    assert [h.heading for h in hits] == [
        "Damage in transit",
        "Settlement timelines",
        "Zandu",
    ]
    first = hits[0]
    assert isinstance(first, DocHit)
    assert first.document == "returns_and_claims_policy"
    assert first.text == "Text of Damage in transit."
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)


def test_score_is_cosine_similarity(three):
    fake = FakeEmbedder({"q": unit(1, 0, 0)})
    scores = {h.heading: h.score for h in search_docs("q", embedder=fake, conn=three)}
    assert scores["Damage in transit"] == pytest.approx(1.0)  # same direction
    assert scores["Settlement timelines"] == pytest.approx(
        1 / math.sqrt(2)
    )  # 45 degrees
    assert scores["Zandu"] == pytest.approx(0.0, abs=1e-6)  # unrelated


def test_k_limits_the_number_of_hits(three):
    fake = FakeEmbedder({"q": unit(0, 0, 1)})
    assert [h.heading for h in search_docs("q", k=1, embedder=fake, conn=three)] == [
        "Zandu"
    ]
    assert len(search_docs("q", k=2, embedder=fake, conn=three)) == 2
    # Asking for more than there are returns all of them.
    assert len(search_docs("q", k=8, embedder=fake, conn=three)) == 3


def test_only_the_asked_strategy_is_searched(three):
    store(three, "product_catalogue", "Zandu", unit(0, 0, 1), strategy="fixed")
    fake = FakeEmbedder({"q": unit(0, 0, 1)})
    by_heading = search_docs("q", k=8, embedder=fake, conn=three)
    fixed = search_docs("q", k=8, embedder=fake, conn=three, strategy="fixed")
    assert len(by_heading) == 3
    assert [(h.heading, round(h.score, 6)) for h in fixed] == [("Zandu", 1.0)]


@pytest.mark.parametrize(
    ("query", "k"), [("", 4), ("   ", 4), ("q", 0), ("q", MAX_K + 1)]
)
def test_bad_input_is_refused_before_the_model_is_called(query, k):
    fake = FakeEmbedder()
    with pytest.raises(ValueError):
        search_docs(query, k=k, embedder=fake)
    assert fake.asked == []


def test_citation_and_dict_form():
    hit = DocHit(7, "returns_and_claims_policy", "Damage in transit", 0, "T", 0.612345)
    assert hit.citation == "[returns_and_claims_policy, Damage in transit]"
    assert hit.as_dict() == {
        "chunk_id": 7,
        "document": "returns_and_claims_policy",
        "heading": "Damage in transit",
        "chunk_index": 0,
        "text": "T",
        "score": 0.6123,
    }


def test_finds_a_real_ingested_section(conn):
    """On the real chunks: a question pointing exactly at a section finds it first."""
    row = conn.execute(
        text(
            "SELECT embedding::text FROM doc_chunks WHERE strategy = 'heading' "
            "AND heading = 'Damage in transit'"
        )
    ).scalar()
    if row is None:
        pytest.skip("Documents not ingested. Run: python scripts/ingest_docs.py")
    vector = [float(x) for x in row.strip("[]").split(",")]
    hits = search_docs("q", embedder=FakeEmbedder({"q": vector}), conn=conn)
    assert len(hits) == 4
    assert hits[0].citation == "[returns_and_claims_policy, Damage in transit]"
    assert hits[0].score == pytest.approx(1.0, abs=1e-5)


def test_the_script_prints_ranked_citations(three, monkeypatch, capsys):
    path = Path(__file__).resolve().parents[1] / "scripts" / "search_docs.py"
    spec = importlib.util.spec_from_file_location("search_docs_script", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    fake = FakeEmbedder({"damage window": unit(1, 0, 0)})
    monkeypatch.setattr(
        script,
        "search_docs",
        lambda q, k, strategy, mode: search_docs(
            q, k, embedder=fake, conn=three, strategy=strategy, mode=mode
        ),
    )
    assert script.main(["damage window", "--k", "2"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "1. 1.000  [returns_and_claims_policy, Damage in transit]"
    assert lines[2].startswith("2. 0.707  [returns_and_claims_policy, Settlement")


# ---------- hybrid: meaning and keywords (Task 4) ----------


def test_hybrid_finds_a_keyword_match_that_cosine_ranks_low(conn):
    conn.execute(text("DELETE FROM doc_chunks"))
    # Close in meaning to the question, but without its words.
    for i in range(5):
        store(conn, "d", f"Similar {i}", unit(1, 0.05 * i, 0))
    # Far in meaning, but it has the word "overdue".
    conn.execute(
        INSERT,
        {
            "strategy": "heading",
            "doc": "distributor_trade_policy",
            "heading": "Credit terms",
            "text": "An invoice more than 45 days overdue puts the account on credit hold.",
            "embedding": to_pgvector(unit(0, 0, 1)),
            "hash": "0" * 64,
        },
    )
    fake = FakeEmbedder({"invoice overdue": unit(1, 0, 0)})
    cosine = search_docs(
        "invoice overdue", k=4, embedder=fake, conn=conn, mode="cosine"
    )
    hybrid = search_docs("invoice overdue", k=4, embedder=fake, conn=conn)
    assert "Credit terms" not in [h.heading for h in cosine]
    assert "Credit terms" in [h.heading for h in hybrid]
    # The score is still the cosine similarity.
    credit = next(h for h in hybrid if h.heading == "Credit terms")
    assert credit.score == pytest.approx(0.0, abs=1e-6)


def test_hybrid_and_cosine_agree_when_no_word_matches(three):
    fake = FakeEmbedder({"zzz": unit(1, 0.1, 0)})
    hybrid = search_docs("zzz", embedder=fake, conn=three)
    cosine = search_docs("zzz", embedder=fake, conn=three, mode="cosine")
    assert [h.chunk_id for h in hybrid] == [h.chunk_id for h in cosine]


def test_an_unknown_mode_is_refused():
    with pytest.raises(ValueError, match="mode"):
        search_docs("q", mode="bm25", embedder=FakeEmbedder())


def test_merge_hits_keeps_chunks_found_by_either_search():
    def hit(cid, heading, score):
        return DocHit(cid, "d", heading, 0, "t", score)

    by_query = [hit(1, "Scheme claims", 0.55), hit(2, "Credit terms", 0.54)]
    by_question = [hit(3, "Order placement", 0.69), hit(2, "Credit terms", 0.64)]
    merged = merge_hits([by_query, by_question], k=3)
    # Found by both, so first; then the best of each list.
    assert [h.heading for h in merged] == [
        "Credit terms",
        "Order placement",
        "Scheme claims",
    ]
    assert merged[0].score == 0.64  # the higher of its two scores
    assert merge_hits([by_query], k=1) == by_query[:1]
