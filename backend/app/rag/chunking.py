"""Cut a Markdown document into chunks.

Two strategies (Task 8 compares them):

  heading  one chunk per "## " section. A section of more than about 300
           tokens is split at paragraph ends (or sentence ends, for a very long
           paragraph) into parts with chunk_index 0, 1, 2 ...
           The text before the first "## " (title, version, owner) becomes the
           section "Introduction".
  fixed    the whole document cut into pieces of 300 tokens, ignoring
           headings. Each piece is cited by the heading where it starts.

Tokens are counted as words and punctuation marks, which is close to what an
embedding model's tokenizer counts for plain English. It only decides where to
split, so it does not need to be exact.

Pure functions: no model, no database, so they are quick to test.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

MAX_TOKENS = 300
INTRO_HEADING = "Introduction"

_TOKEN = re.compile(r"\w+|[^\w\s]")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Chunk:
    doc_name: str  # the file name without .md, e.g. returns_and_claims_policy
    heading: str  # the "## " heading, e.g. Damage in transit
    chunk_index: int  # 0, or the part number of a split section
    text: str
    token_count: int
    title: str  # the document's "# " title, e.g. Returns and Claims Policy

    @property
    def embed_text(self) -> str:
        """What the model embeds: the title and heading say what the text is about."""
        return f"{self.title} - {self.heading}\n\n{self.text}"

    @property
    def content_hash(self) -> str:
        """Changes whenever the embedded text changes, so ingest re-embeds it."""
        return hashlib.sha256(self.embed_text.encode("utf-8")).hexdigest()


def count_tokens(text: str) -> int:
    return len(_TOKEN.findall(text))


def _sections(markdown: str) -> tuple[str, list[tuple[str, str]]]:
    """Return the title and the (heading, body) sections, in order."""
    title = ""
    heading = INTRO_HEADING
    lines: list[str] = []
    sections: list[tuple[str, str]] = []
    for line in markdown.splitlines():
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("## "):
            sections.append((heading, "\n".join(lines).strip()))
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    sections.append((heading, "\n".join(lines).strip()))
    return title, [(h, body) for h, body in sections if body]


def _pieces(paragraph: str, max_tokens: int) -> list[str]:
    """A paragraph, or its sentences if the paragraph alone is too long."""
    if count_tokens(paragraph) <= max_tokens:
        return [paragraph]
    return [s for s in _SENTENCE_END.split(paragraph) if s]


def _pack(pieces: list[str], max_tokens: int, joiner: str) -> list[str]:
    """Join pieces in order into parts of at most max_tokens (one long piece
    stays whole). The parts are then evened out so the last one is not tiny."""
    total = sum(count_tokens(p) for p in pieces)
    if total <= max_tokens:
        return [joiner.join(pieces)]
    parts_needed = -(-total // max_tokens)  # ceiling
    target = -(-total // parts_needed)
    parts: list[str] = []
    current: list[str] = []
    size = 0
    for piece in pieces:
        tokens = count_tokens(piece)
        if current and (size + tokens > max_tokens or size >= target):
            parts.append(joiner.join(current))
            current, size = [], 0
        current.append(piece)
        size += tokens
    if current:
        parts.append(joiner.join(current))
    return parts


def split_by_heading(
    doc_name: str, markdown: str, max_tokens: int = MAX_TOKENS
) -> list[Chunk]:
    title, sections = _sections(markdown)
    chunks: list[Chunk] = []
    for heading, body in sections:
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
        pieces = [piece for p in paragraphs for piece in _pieces(p, max_tokens)]
        for index, text in enumerate(_pack(pieces, max_tokens, "\n\n")):
            chunks.append(
                Chunk(doc_name, heading, index, text, count_tokens(text), title)
            )
    return chunks


def split_fixed(doc_name: str, markdown: str, size: int = MAX_TOKENS) -> list[Chunk]:
    """Cut the body text into pieces of `size` tokens, headings ignored."""
    title, sections = _sections(markdown)
    # Every word, with the heading of the section it is in.
    words: list[tuple[str, str]] = [
        (word, heading) for heading, body in sections for word in body.split()
    ]
    chunks: list[Chunk] = []
    start = 0
    while start < len(words):
        end, tokens = start, 0
        while end < len(words) and (tokens == 0 or tokens < size):
            tokens += count_tokens(words[end][0])
            end += 1
        text = " ".join(word for word, _ in words[start:end])
        heading = words[start][1]
        chunks.append(
            Chunk(doc_name, heading, len(chunks), text, count_tokens(text), title)
        )
        start = end
    return chunks


STRATEGIES = {"heading": split_by_heading, "fixed": split_fixed}
