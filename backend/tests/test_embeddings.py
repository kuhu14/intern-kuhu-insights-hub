"""Week 10, Task 2: the embedding client, with a fake in place of Ollama."""

import importlib.util
import math
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from app.config import settings
from app.rag.embeddings import (
    BATCH_SIZE,
    EMBEDDING_DIM,
    EmbeddingError,
    OllamaEmbedder,
    query_prefix,
    to_pgvector,
)


class FakeOllama:
    def __init__(self, dim=EMBEDDING_DIM, error=None):
        self.dim = dim
        self.error = error
        self.calls: list[dict] = []

    def embed(self, model, input):
        self.calls.append({"model": model, "input": list(input)})
        if self.error:
            raise self.error
        return SimpleNamespace(
            embeddings=[[3.0, 4.0] + [0.0] * (self.dim - 2)] * len(input)
        )


def embedder(fake, model="snowflake-arctic-embed:33m"):
    cfg = settings.model_copy(update={"embed_model": model})
    return OllamaEmbedder(cfg, raw=fake)


def test_the_size_matches_the_doc_chunks_migration():
    path = (
        Path(__file__).resolve().parents[1]
        / "alembic"
        / "versions"
        / "0009_doc_chunks.py"
    )
    spec = importlib.util.spec_from_file_location("migration_0009", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    assert migration.EMBEDDING_DIM == EMBEDDING_DIM


def test_vectors_are_scaled_to_length_one():
    vectors = embedder(FakeOllama()).embed_documents(["a", "b"])
    assert len(vectors) == 2
    assert math.isclose(math.sqrt(sum(x * x for x in vectors[0])), 1.0)
    assert vectors[0][:2] == [0.6, 0.8]


def test_documents_are_sent_in_batches():
    fake = FakeOllama()
    texts = [f"t{i}" for i in range(BATCH_SIZE * 2 + 1)]
    assert len(embedder(fake).embed_documents(texts)) == len(texts)
    assert [len(c["input"]) for c in fake.calls] == [BATCH_SIZE, BATCH_SIZE, 1]
    assert embedder(fake).embed_documents([]) == []


def test_questions_get_the_models_search_instruction():
    fake = FakeOllama()
    embedder(fake).embed_query("What is the damage claim window?")
    assert fake.calls[0]["input"] == [
        query_prefix("snowflake-arctic-embed:33m") + "What is the damage claim window?"
    ]
    # Documents never get it, and models without one get nothing.
    embedder(fake).embed_documents(["A section."])
    assert fake.calls[1]["input"] == ["A section."]
    assert query_prefix("all-minilm") == ""


def test_a_model_of_the_wrong_size_is_refused():
    with pytest.raises(EmbeddingError, match="768 numbers"):
        embedder(FakeOllama(dim=768), model="nomic-embed-text").embed_query("x")


def test_ollama_not_running_gives_a_clear_error():
    fake = FakeOllama(error=httpx.ConnectError("refused"))
    with pytest.raises(EmbeddingError, match="ollama pull snowflake-arctic-embed:33m"):
        embedder(fake).embed_documents(["x"])


def test_pgvector_text_form():
    assert to_pgvector([0.5, -1, 2]) == "[0.5,-1.0,2.0]"
