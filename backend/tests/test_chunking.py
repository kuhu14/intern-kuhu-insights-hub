"""Week 10, Task 2: cutting the documents into chunks (no model, no database)."""

from pathlib import Path

import pytest

from app.config import settings
from app.rag.chunking import (
    INTRO_HEADING,
    MAX_TOKENS,
    count_tokens,
    split_by_heading,
    split_fixed,
)
from app.rag.ingest import read_chunks

DOC = """# Test Policy

Version 1. Owner: Testing.

## Short section

One short paragraph.

## Long section

{long}
"""
# Four paragraphs of 100 tokens: 400 in all, more than MAX_TOKENS.
PARAGRAPH = " ".join(["word"] * 99) + "."
LONG_DOC = DOC.format(long="\n\n".join([PARAGRAPH] * 4))


def test_the_five_documents_give_at_least_20_chunks():
    files, chunks = read_chunks(settings.docs_dir)
    assert files == 5
    assert len(chunks) >= 20
    assert {c.doc_name for c in chunks} == {
        Path(f).stem for f in settings.docs_dir.glob("*.md")
    }
    assert all(c.text and c.token_count > 0 for c in chunks)


def test_one_chunk_per_section_keeps_document_and_heading():
    chunks = split_by_heading("test_policy", DOC.format(long="Some text."))
    assert [(c.heading, c.chunk_index) for c in chunks] == [
        (INTRO_HEADING, 0),
        ("Short section", 0),
        ("Long section", 0),
    ]
    assert all(c.doc_name == "test_policy" and c.title == "Test Policy" for c in chunks)
    assert chunks[1].text == "One short paragraph."
    # The model sees the title and heading too.
    assert chunks[1].embed_text.startswith("Test Policy - Short section")


def test_a_section_over_300_tokens_is_split_at_paragraphs():
    long_parts = [
        c for c in split_by_heading("t", LONG_DOC) if c.heading == "Long section"
    ]
    assert [c.chunk_index for c in long_parts] == [0, 1]
    assert all(c.token_count <= MAX_TOKENS for c in long_parts)
    assert sum(c.token_count for c in long_parts) == 4 * count_tokens(PARAGRAPH)
    # Split between paragraphs, never inside one.
    assert all(PARAGRAPH in c.text.split("\n\n") for c in long_parts)


def test_a_very_long_paragraph_is_split_at_sentences():
    sentence = " ".join(["word"] * 49) + "."
    chunks = split_by_heading("t", DOC.format(long=" ".join([sentence] * 8)))
    long_parts = [c for c in chunks if c.heading == "Long section"]
    assert len(long_parts) == 2
    assert all(c.token_count <= MAX_TOKENS for c in long_parts)
    assert all(c.text.endswith(".") for c in long_parts)


def test_fixed_chunks_are_about_300_tokens_and_cover_all_the_text():
    chunks = split_fixed("t", LONG_DOC)
    assert [c.chunk_index for c in chunks] == list(range(len(chunks)))
    assert all(c.token_count <= MAX_TOKENS + 5 for c in chunks)
    assert all(c.token_count >= MAX_TOKENS - 5 for c in chunks[:-1])
    body_words = [
        word
        for line in LONG_DOC.splitlines()
        if not line.startswith("#")
        for word in line.split()
    ]
    assert " ".join(c.text for c in chunks).split() == body_words


@pytest.mark.parametrize("strategy", [split_by_heading, split_fixed])
def test_chunking_is_the_same_every_run(strategy):
    first = strategy("t", LONG_DOC)
    assert first == strategy("t", LONG_DOC)
    assert [c.content_hash for c in first] == [
        c.content_hash for c in strategy("t", LONG_DOC)
    ]


def test_the_hash_changes_when_the_text_changes():
    before = split_by_heading("t", DOC.format(long="Claims within 7 days."))
    after = split_by_heading("t", DOC.format(long="Claims within 10 days."))
    assert before[0].content_hash == after[0].content_hash  # untouched section
    assert before[2].content_hash != after[2].content_hash
