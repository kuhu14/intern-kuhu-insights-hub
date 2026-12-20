"""Turn text into embedding vectors with a local model served by Ollama.

The model is a setting (EMBED_MODEL in .env). The default is
snowflake-arctic-embed:33m: the small (33M parameter) sentence-transformers
model Snowflake/snowflake-arctic-embed-s, 384 numbers per text, run by the
Ollama already used for chat. Download it once with:

    ollama pull snowflake-arctic-embed:33m

all-minilm (sentence-transformers/all-MiniLM-L6-v2) also gives 384 numbers and
works without other changes. A model of another size needs a migration that
changes vector(384) in doc_chunks, and EMBEDDING_DIM here.

Documents and questions are embedded a little differently: arctic-embed was
trained to see an instruction in front of a search question, so
embed_query() adds it. Vectors are scaled to length 1, so cosine similarity
is a plain dot product.

Only the model, the number of texts and the time are logged, never the text.
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Sequence
from typing import Any, Protocol

import httpx
import ollama

from app.config import Settings, settings

logger = logging.getLogger(__name__)

# Must match vector(384) in migration 0009_doc_chunks.
EMBEDDING_DIM = 384

# Text some models expect in front of a search question (not of documents).
QUERY_PREFIXES = {
    "snowflake-arctic-embed": "Represent this sentence for searching relevant "
    "passages: ",
}

# How many texts go to Ollama in one call.
BATCH_SIZE = 16


class EmbeddingError(Exception):
    """The embedding model could not be reached or gave the wrong vectors."""


class Embedder(Protocol):
    """What ingest and search need. Tests pass a fake with these two methods."""

    model: str

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def query_prefix(model: str) -> str:
    base = model.split(":")[0]
    return QUERY_PREFIXES.get(base, "")


def _unit(vector: Sequence[float]) -> list[float]:
    length = math.sqrt(sum(x * x for x in vector))
    if length == 0:
        raise EmbeddingError("The model returned an all-zero vector.")
    return [x / length for x in vector]


class OllamaEmbedder:
    def __init__(self, cfg: Settings = settings, raw: Any | None = None) -> None:
        self.model = cfg.embed_model
        # `raw` lets tests pass a fake in place of the real ollama.Client.
        self._raw = raw or ollama.Client(
            host=cfg.ollama_url,
            timeout=httpx.Timeout(
                cfg.llm_timeout_seconds, connect=cfg.llm_connect_timeout_seconds
            ),
        )

    def _embed(self, texts: Sequence[str]) -> list[list[float]]:
        started = time.perf_counter()
        vectors: list[list[float]] = []
        try:
            for start in range(0, len(texts), BATCH_SIZE):
                batch = list(texts[start : start + BATCH_SIZE])
                response = self._raw.embed(model=self.model, input=batch)
                vectors.extend(response.embeddings)
        except (ConnectionError, httpx.TransportError, ollama.ResponseError) as exc:
            raise EmbeddingError(
                f"Could not embed with {self.model} through Ollama ({exc}). Is "
                f"Ollama running, and was 'ollama pull {self.model}' run?"
            ) from exc
        if len(vectors) != len(texts):
            raise EmbeddingError(f"Asked for {len(texts)} vectors, got {len(vectors)}.")
        for vector in vectors:
            if len(vector) != EMBEDDING_DIM:
                raise EmbeddingError(
                    f"{self.model} gives {len(vector)} numbers per text, but "
                    f"doc_chunks stores {EMBEDDING_DIM}. Use a {EMBEDDING_DIM}-number "
                    "model, or change the table with a new migration."
                )
        logger.info(
            "embed model=%s texts=%d duration_ms=%.0f",
            self.model,
            len(texts),
            (time.perf_counter() - started) * 1000,
        )
        return [_unit(v) for v in vectors]

    def embed_documents(self, texts: Sequence[str]) -> list[list[float]]:
        if not texts:
            return []
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([query_prefix(self.model) + text])[0]


def to_pgvector(vector: Sequence[float]) -> str:
    """The text form pgvector reads: [0.1,0.2,...]. Use with CAST(... AS vector)."""
    return "[" + ",".join(repr(float(x)) for x in vector) + "]"
