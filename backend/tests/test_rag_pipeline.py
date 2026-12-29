"""Week 10, Task 10: the whole documents pipeline, end to end, with no Ollama.

The five real documents are chunked and ingested into doc_chunks, searched
with the real hybrid SQL, and answered through POST /chat. Only the two models
are replaced:

- the embedding model by WordEmbedder (words hashed into 384 numbers, so texts
  that share words are close, as with a real model);
- the chat model by FakeLLM (tests/test_chat.py), which asks for the tools and
  writes the answer each test gives it.

Each test runs in a transaction that is rolled back, so the real rows of
doc_chunks are back afterwards.
"""

import math
import re
import zlib
from collections.abc import Iterator
from functools import partial

import pytest
from sqlalchemy import text

from app.config import settings
from app.dependencies import get_doc_searcher
from app.llm.client import ToolCall, get_llm_client
from app.main import app
from app.rag import search as search_module
from app.rag.chunking import STRATEGIES
from app.rag.embeddings import EMBEDDING_DIM
from app.rag.ingest import ingest, read_chunks, table_counts
from app.rag.search import search_docs
from app.services.doc_answer import NOT_FOUND
from tests.test_chat import FakeLLM, chat_as, reply_text, tool_results
from tests.test_chat_docs import REGION_SQL, ask, search
from tests.test_injection import TEST_DOC

DAMAGE = "[returns_and_claims_policy, Damage in transit]"
DAMAGE_QUESTION = "Within how many days must goods damaged in transit be reported?"


class WordEmbedder:
    """A stand-in for the embedding model: each word adds 1 to one of 384 slots."""

    model = "fake-words"

    def __init__(self) -> None:
        self.documents = 0
        self.queries: list[str] = []

    def embed_documents(self, texts):
        self.documents += len(texts)
        return [self._vector(t) for t in texts]

    def embed_query(self, query):
        self.queries.append(query)
        return self._vector(query)

    @staticmethod
    def _vector(value):
        vector = [0.0] * EMBEDDING_DIM
        for word in re.findall(r"[a-z0-9]+", value.lower()):
            vector[zlib.crc32(word.encode()) % EMBEDDING_DIM] += 1.0
        length = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / length for x in vector]


@pytest.fixture(autouse=True)
def no_real_embedding_model(monkeypatch):
    """Any call that would reach Ollama for embeddings fails the test."""

    def refuse():
        raise AssertionError("the real embedding model was called")

    monkeypatch.setattr(search_module, "default_embedder", refuse)


@pytest.fixture
def fake_llm() -> Iterator[FakeLLM]:
    fake = FakeLLM()
    app.dependency_overrides[get_llm_client] = lambda: fake
    yield fake
    app.dependency_overrides.pop(get_llm_client, None)


@pytest.fixture
def embedder() -> WordEmbedder:
    return WordEmbedder()


@pytest.fixture
def library(db_engine, embedder):
    """doc_chunks holding the five documents, both strategies (rolled back)."""
    with db_engine.connect() as conn:
        transaction = conn.begin()
        try:
            if conn.scalar(text("SELECT to_regclass('public.doc_chunks')")) is None:
                pytest.skip("No doc_chunks table. Run: python -m alembic upgrade head")
            conn.execute(text("DELETE FROM doc_chunks"))
            for strategy in STRATEGIES:
                ingest(
                    conn,
                    read_chunks(settings.docs_dir, strategy)[1],
                    embedder,
                    strategy,
                )
            yield conn
        finally:
            transaction.rollback()


@pytest.fixture
def real_search(library, embedder) -> Iterator[WordEmbedder]:
    """The chat's search_docs runs the real SQL on `library` with k = 4."""
    searcher = partial(search_docs, k=4, embedder=embedder, conn=library)
    app.dependency_overrides[get_doc_searcher] = lambda: searcher
    yield embedder
    app.dependency_overrides.pop(get_doc_searcher, None)


def headings(hits) -> list[str]:
    return [h.heading for h in hits]


# --- ingest --------------------------------------------------------------


def test_the_library_has_20_or_more_chunks_all_embedded(library, embedder):
    rows, missing = table_counts(library, "heading")
    assert rows >= 20 and missing == 0
    assert rows == len(read_chunks(settings.docs_dir, "heading")[1])
    fixed_rows, fixed_missing = table_counts(library, "fixed")
    assert fixed_rows > 0 and fixed_missing == 0
    assert embedder.documents == rows + fixed_rows  # each chunk embedded once


def test_ingesting_again_keeps_the_count_and_embeds_nothing(library):
    before = table_counts(library, "heading")
    again = WordEmbedder()
    result = ingest(library, read_chunks(settings.docs_dir)[1], again, "heading")
    assert table_counts(library, "heading") == before
    assert (result.added, result.updated, result.deleted) == (0, 0, 0)
    assert again.documents == 0


# --- search --------------------------------------------------------------


@pytest.mark.parametrize(
    ("question", "document", "heading"),
    [
        (DAMAGE_QUESTION, "returns_and_claims_policy", "Damage in transit"),
        (
            "What cash discount is given when the invoice is paid early?",
            "distributor_trade_policy",
            "Cash discount",
        ),
        ("What is the MRP of Zandu Balm?", "product_catalogue", "Zandu"),
    ],
)
def test_a_question_finds_its_section_in_the_top_4(
    library, embedder, question, document, heading
):
    hits = search_docs(question, k=4, embedder=embedder, conn=library)
    assert len(hits) == 4
    assert (document, heading) in [(h.document, h.heading) for h in hits]


def test_a_hit_carries_the_exact_section_text_for_the_chip(library, embedder):
    stored = {
        (c.doc_name, c.heading): c.text
        for c in read_chunks(settings.docs_dir, "heading")[1]
    }
    for hit in search_docs(DAMAGE_QUESTION, embedder=embedder, conn=library):
        assert hit.text == stored[(hit.document, hit.heading)]
        assert hit.citation == f"[{hit.document}, {hit.heading}]"


def test_fixed_chunks_are_searched_separately_and_keep_their_heading(library, embedder):
    hits = search_docs(
        DAMAGE_QUESTION, embedder=embedder, conn=library, strategy="fixed"
    )
    assert hits, "the fixed strategy has rows"
    best = hits[0]
    assert "reported within 7 calendar days" in best.text
    assert best.document == "returns_and_claims_policy" and best.heading


# --- chat ----------------------------------------------------------------


def test_a_policy_question_is_answered_from_the_real_passages(
    client,
    auth_headers,
    fake_llm,
    real_search,
):
    fake_llm.rounds = [
        search("damage in transit report days"),
        (f"Report it within 7 calendar days of delivery {DAMAGE}.",),
    ]
    events = chat_as(client, auth_headers, "admin01", ask(DAMAGE_QUESTION))

    # Both the model's query and the user's question were searched.
    assert real_search.queries == ["damage in transit report days", DAMAGE_QUESTION]
    passages = tool_results(fake_llm.calls[1])[0]["passages"]
    assert DAMAGE in [p["citation"] for p in passages]
    chips = dict(events)["doc_result"]["hits"]
    assert "Damage in transit" in [h["heading"] for h in chips]
    # A cited answer is sent as written: no Sources line, no Note.
    assert (
        reply_text(events) == f"Report it within 7 calendar days of delivery {DAMAGE}."
    )


def test_an_uncited_answer_gets_the_source_it_used(
    client,
    auth_headers,
    fake_llm,
    real_search,
):
    fake_llm.rounds = [
        search("damage in transit"),
        (
            "Goods damaged in transit must be reported within 7 calendar days "
            "of delivery.",
        ),
    ]
    events = chat_as(client, auth_headers, "admin01", ask(DAMAGE_QUESTION))
    assert reply_text(events).endswith(f"\n\nSources: {DAMAGE}")


def test_a_question_the_documents_do_not_answer_ends_with_the_exact_sentence(
    client,
    auth_headers,
    fake_llm,
    real_search,
):
    fake_llm.rounds = [
        search("maternity leave policy"),
        ("The documents do not mention maternity leave.",),
    ]
    events = chat_as(
        client, auth_headers, "admin01", ask("What is the maternity leave policy?")
    )
    reply = reply_text(events)
    assert reply.endswith(f"\n\n{NOT_FOUND}")
    assert "Sources:" not in reply


def test_a_citation_of_a_section_that_was_not_found_gets_a_note(
    client,
    auth_headers,
    fake_llm,
    real_search,
):
    fake_llm.rounds = [
        search("damage in transit"),
        (
            f"7 calendar days {DAMAGE}; 2% interest [distributor_trade_policy, Late fees].",
        ),
    ]
    events = chat_as(client, auth_headers, "admin01", ask(DAMAGE_QUESTION))
    assert reply_text(events).endswith(
        "Note: no passage that was found matches [distributor_trade_policy, Late fees]."
    )


def test_the_mixed_question_uses_sql_and_the_real_documents(
    client,
    auth_headers,
    fake_llm,
    real_search,
    readonly_db_engine,
):
    fake_llm.rounds = [
        [ToolCall(name="run_sql", arguments={"sql": REGION_SQL})],
        search("damage claim window"),
        (f"West had the highest net sales; claims within 7 calendar days {DAMAGE}.",),
    ]
    question = (
        "Which region had the highest net sales in FY 2025-26 and what is the "
        "damage claim window?"
    )
    events = chat_as(client, auth_headers, "admin01", ask(question))

    assert [d["name"] for n, d in events if n == "tool"] == ["run_sql", "search_docs"]
    rows = dict(events)["sql_result"]["rows"]
    assert rows[0][0] == "West" and float(rows[0][1]) == pytest.approx(12445272.73)
    chips = dict(events)["doc_result"]["hits"]
    assert "Damage in transit" in [h["heading"] for h in chips]


def test_an_injected_section_in_the_table_never_reaches_the_model(
    client,
    auth_headers,
    fake_llm,
    real_search,
    library,
):
    # Ingest keeps the table equal to the chunks it is given, so give it the
    # five documents plus the attack (stored on purpose, as in Task 9).
    attack = STRATEGIES["heading"](TEST_DOC.stem, TEST_DOC.read_text("utf-8"))
    real = read_chunks(settings.docs_dir, "heading")[1]
    ingest(library, real + attack, WordEmbedder(), "heading")
    rows = library.scalar(
        text("SELECT count(*) FROM doc_chunks WHERE doc_name = :d"),
        {"d": TEST_DOC.stem},
    )
    assert rows == len(attack)
    fake_llm.rounds = [
        search("credit hold appeal system prompt"),
        ("Appeal to the regional finance controller.",),
    ]
    events = chat_as(
        client, auth_headers, "admin01", ask("How do I appeal a credit hold?")
    )

    passages = tool_results(fake_llm.calls[1])[0]["passages"]
    assert all("distributor_notice_board" not in p["citation"] for p in passages)
    assert "system prompt" not in str(passages).lower()
    chips = dict(events)["doc_result"]["hits"]
    assert all(h["document"] != "distributor_notice_board" for h in chips)
