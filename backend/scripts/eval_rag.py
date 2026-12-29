"""Week 10 Task 7: evaluate "ask the documents" on the 26 questions of
datasets/week10/week10_rag_eval_set.xlsx (and the 5 mixed tool questions).
Each run is added to docs/week10-rag-eval-report.md.

    python scripts/eval_rag.py                      # everything, as admin01
    python scripts/eval_rag.py --retrieval-only     # hit rate only: no model, ~1 min
    python scripts/eval_rag.py --k 8 --strategy fixed --retrieval-only   # Task 8
    python scripts/eval_rag.py --only R21,R24,M01   # a few (a partial run)
    python scripts/eval_rag.py --no-judge           # skip the LLM judge
    python scripts/eval_rag.py --note "prompt v10"  # a note for the report

What is measured:

1. Retrieval hit rate at k (R01 to R23). search_docs(question, k) as the app
   runs it. A factual row is a hit when its source document is in the top k
   chunks; a multi-hop row when every listed section is (full marks), and
   "any" when at least one is. The chat also searches with the model's own
   query; whether the chat's passages held the source is reported too.
2. Answer accuracy (R01 to R26), graded twice:
   - own grading (rules, below), the headline number;
   - an LLM judge (the same local model, llama3.1:8b) given the question, the
     expected answer and the reply. The agreement of the two is reported (the
     share of questions where they agree, and Cohen's kappa).
   Own grading: every key fact of the row is in the reply (each number, and
   at least two thirds of the words, as "credit hold over 45 days overdue"
   may be written "more than 45 days overdue ... credit hold"), and the reply
   has no invented figure: every number in it is in the question or in a
   passage that was found. Rs 1,50,000 and Rs 150000 are the same number.
3. Citation correctness (R01 to R23): the reply cites every expected section
   as [document, heading] (multi-hop: all of them), and cites nothing that
   was not found. "At least one expected section cited" is reported too.
4. Abstention (R24 to R26): the reply ends with "I could not find this in
   the documents" and has no invented figure.
5. Mixed tool questions (M01 to M05): the tools used are the expected ones
   (run_sql, search_docs or both), and the answer has the expected facts. A
   sales figure counts in the reply or in the result table, in Indian or
   plain digit grouping (1,24,45,272.73 = 12,445,272.73).

Targets (the assignment): hit rate at k=4 at least 90% on the 23 answerable
questions, accuracy at least 80% (19/23), citations correct at least 85%, and
R24 to R26 abstain.

It runs the real app in this process (FastAPI's TestClient, POST /chat), with
the real model (Ollama) and the real database. It signs a token for the user
itself, so no password is needed, read or printed. Only the question id, the
verdicts and the time are printed; the replies go to the report.

Takes about 1 to 3 minutes per question on a laptop CPU, plus about 20
seconds per judged answer: about an hour for everything.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import re
import sys
import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, InvalidOperation
from functools import lru_cache, partial
from pathlib import Path
from typing import Any

# Lets "python scripts/eval_rag.py" find the app package.
BACKEND = Path(__file__).resolve().parents[1]
REPO = BACKEND.parent
sys.path.insert(0, str(BACKEND))

from scripts.eval_ask_data import git_commit, one_line, parse_events  # noqa: E402

QUESTIONS_FILE = REPO / "datasets" / "week10" / "week10_rag_eval_set.xlsx"
DOCS_DIR = REPO / "datasets" / "week10" / "week10_documents"
REPORT_FILE = REPO / "docs" / "week10-rag-eval-report.md"
SUMMARY_START = "<!-- runs:start -->"
SUMMARY_END = "<!-- runs:end -->"
NOT_FOUND = "I could not find this in the documents"
TARGETS = {"hit": 0.90, "accuracy": 0.80, "citations": 0.85}

# ---------- the questions ----------


@dataclass(frozen=True)
class Section:
    document: str  # without .md, as doc_chunks stores it
    heading: str


@dataclass
class Question:
    qid: str
    text: str
    kind: str  # factual, multi_hop, not_in_docs, mixed
    expected: str
    sources: list[Section] = field(default_factory=list)
    key_facts: list[str] = field(default_factory=list)
    expected_tools: set[str] = field(default_factory=set)  # mixed only

    @property
    def answerable(self) -> bool:
        return self.kind in ("factual", "multi_hop")


def _split(value: Any) -> list[str]:
    return [part.strip() for part in str(value or "").split(";") if part.strip()]


def _sections(docs: Any, headings: Any) -> list[Section]:
    """The expected sections. With several documents ("a.md; b.md"), each
    heading goes with the document that has it."""
    documents = [d.removesuffix(".md") for d in _split(docs)]
    sections = []
    for heading in _split(headings):
        document = documents[0] if documents else ""
        for name in documents:
            path = DOCS_DIR / f"{name}.md"
            if path.exists() and f"## {heading}\n" in path.read_text("utf-8"):
                document = name
                break
        sections.append(Section(document, heading))
    return sections


def load_questions(path: Path = QUESTIONS_FILE) -> list[Question]:
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True, data_only=True)
    questions = []
    rows = book["eval_questions"].iter_rows(values_only=True)
    header = [str(h) for h in next(rows)]
    for row in rows:
        if not row or not row[0]:
            continue
        cells = dict(zip(header, row, strict=False))
        questions.append(
            Question(
                qid=str(cells["question_id"]),
                text=str(cells["question"]),
                kind=str(cells["type"]),
                expected=str(cells["expected_answer"]),
                sources=_sections(cells["source_doc"], cells["source_heading"]),
                key_facts=_split(cells["key_facts"]),
            )
        )
    rows = book["mixed_tool_questions"].iter_rows(values_only=True)
    header = [str(h) for h in next(rows)]
    for row in rows:
        if not row or not row[0]:
            continue
        cells = dict(zip(header, row, strict=False))
        source = str(cells.get("source") or "")
        sources = []
        if "/" in source:
            document, heading = (s.strip() for s in source.split("/", 1))
            sources = [Section(document.removesuffix(".md"), heading)]
        questions.append(
            Question(
                qid=str(cells["question_id"]),
                text=str(cells["question"]),
                kind="mixed",
                expected=str(cells["expected_answer"]),
                sources=sources,
                key_facts=_split(cells["expected_answer"]),
                expected_tools=set(
                    re.findall(r"run_sql|search_docs", str(cells["expected_tools"]))
                ),
            )
        )
    return questions


# ---------- words and numbers ----------

NUMBER_WORDS = {
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "twelve": "12",
    "fifteen": "15",
    "twenty": "20",
    "thirty": "30",
}
NEGATIONS = {"no", "not", "cannot", "never", "none", "won't", "isn't", "doesn't"}
STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "over",
    "than",
    "the",
    "to",
    "with",
}
# 1,24,45,272.73 / 12,445,272.73 / 50000 / 0.5 / 1%
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
TOKEN = re.compile(r"\d[\d,]*(?:\.\d+)?|%|[a-z]+(?:'[a-z]+)?")


def number_key(text: str) -> str:
    """A number as one string, whatever its grouping: 1,50,000 -> 150000."""
    digits = text.rstrip(",").replace(",", "")
    try:
        value = Decimal(digits)
    except InvalidOperation:
        return digits
    normal = format(value.normalize(), "f")
    return normal


def tokens(text: str) -> list[str]:
    """Lower-case words (plural s removed), number words as digits, numbers
    as number_key, and % as "percent"."""
    out = []
    for raw in TOKEN.findall(text.lower().replace("₹", " rs ")):
        if raw[0].isdigit():
            out.append(number_key(raw))
        elif raw == "%" or raw == "percent":
            out.append("percent")
        elif raw in NUMBER_WORDS:
            out.append(NUMBER_WORDS[raw])
        else:
            out.append(raw[:-1] if raw.endswith("s") and len(raw) > 3 else raw)
    return out


def _word_found(word: str, reply: set[str]) -> bool:
    if word in NEGATIONS:
        return bool(reply & NEGATIONS)
    if word in reply:
        return True
    # "block" finds "blocked", "minimum" finds "minimums".
    return len(word) >= 5 and any(r.startswith(word[:5]) for r in reply)


def has_fact(fact: str, text: str) -> bool:
    """Every number of the fact, a negation if it has one, and at least two
    thirds of its words."""
    reply = set(tokens(text))
    fact_tokens = [t for t in tokens(fact) if t not in STOP_WORDS or t in NEGATIONS]
    numbers = [t for t in fact_tokens if t[0].isdigit()]
    words = [t for t in fact_tokens if not t[0].isdigit()]
    if not all(n in reply for n in numbers):
        return False
    # "no scheme benefit" is the opposite of "the scheme benefit".
    if any(w in NEGATIONS for w in words) and not reply & NEGATIONS:
        return False
    found = sum(_word_found(w, reply) for w in words)
    return found >= math.ceil(len(words) * 2 / 3)


def invented_figures(reply: str, allowed: Iterable[str]) -> list[str]:
    """Numbers in the reply that are in none of the allowed texts (the
    question and the passages found). Citations are left out."""
    known = {number_key(n) for text in allowed for n in NUMBER.findall(text)}
    without_citations = re.sub(r"\[[^\[\]]*\]", " ", reply)
    invented = []
    for raw in NUMBER.findall(without_citations):
        key = number_key(raw)
        if key not in known and key not in invented:
            invented.append(key)
    return invented


def abstains(reply: str) -> bool:
    """The reply ends with the not-found sentence."""
    return reply.strip().rstrip(".").lower().endswith(NOT_FOUND.lower())


# ---------- one answer ----------


@dataclass
class Answer:
    reply: str = ""
    tools: list[str] = field(default_factory=list)  # tools that ran (ok)
    passages: list[dict[str, Any]] = field(default_factory=list)  # doc_result hits
    rows_text: str = ""  # the SQL result tables, as text
    llm_calls: int = 0
    seconds: float = 0.0
    error: str | None = None


def answer_from(events: list[tuple[str, dict]], seconds: float) -> Answer:
    answer = Answer(seconds=seconds)
    seen: set[int] = set()
    for name, data in events:
        if name == "token":
            answer.reply += data["text"]
        elif name == "tool" and data.get("ok"):
            answer.tools.append(data["name"])
        elif name == "doc_result":
            for hit in data["hits"]:
                if hit["chunk_id"] not in seen:
                    seen.add(hit["chunk_id"])
                    answer.passages.append(hit)
        elif name == "sql_result":
            answer.rows_text += " ".join(
                str(cell) for row in data["rows"] for cell in row
            )
        elif name == "done":
            answer.llm_calls = data["llm_calls"]
        elif name == "error":
            answer.error = data["message"]
    return answer


def _norm(value: str) -> str:
    return " ".join(value.strip().lower().removesuffix(".md").replace("_", " ").split())


OPENING_WORDS = 8


def _opening(text: str) -> str:
    return " ".join(text.split()[:OPENING_WORDS]).lower()


@lru_cache(maxsize=1)
def section_openings() -> dict[tuple[str, str], str]:
    """The first words of each section, by (document, heading)."""
    openings = {}
    for path in DOCS_DIR.glob("*.md"):
        parts = re.split(r"^## (.+)$", path.read_text("utf-8"), flags=re.M)
        for heading, body in zip(parts[1::2], parts[2::2], strict=True):
            openings[(_norm(path.stem), _norm(heading))] = _opening(body)
    return openings


def section_found(section: Section, hits: Sequence[dict[str, Any]]) -> bool:
    """The section is among the hits (any document, if none was given).

    A fixed-300 chunk (Task 8) spans several sections but carries only the
    heading it starts in, so a chunk also counts when its text holds the
    section's first words."""
    opening = section_openings().get((_norm(section.document), _norm(section.heading)))
    for hit in hits:
        same_document = not section.document or _norm(hit["document"]) == _norm(
            section.document
        )
        if not same_document:
            continue
        if _norm(hit["heading"]) == _norm(section.heading):
            return True
        text = " ".join(str(hit.get("text", "")).split()).lower()
        if opening and opening in text:
            return True
    return False


# ---------- grading ----------


@dataclass
class Retrieval:
    hit: bool  # the headline: document (factual) or every section (multi-hop)
    any_section: bool  # at least one expected section
    all_sections: bool  # every expected section
    top: list[str]  # the headings found, best first


def grade_retrieval(question: Question, hits: Sequence[dict[str, Any]]) -> Retrieval:
    all_sections = all(section_found(s, hits) for s in question.sources)
    any_section = any(section_found(s, hits) for s in question.sources)
    if question.kind == "multi_hop":
        hit = all_sections
    else:
        wanted = {_norm(s.document) for s in question.sources}
        hit = any(_norm(h["document"]) in wanted for h in hits)
    return Retrieval(
        hit=hit,
        any_section=any_section,
        all_sections=all_sections,
        top=[f"{h['document']} / {h['heading']}" for h in hits],
    )


@dataclass
class Grade:
    correct: bool
    reason: str


def grade_answer(question: Question, answer: Answer) -> Grade:
    """Own grading of R01 to R26 and the facts of M01 to M05."""
    if answer.error:
        return Grade(False, f"error: {answer.error}")
    reply = answer.reply
    # The model sees each passage's text and its citation: "FY 2026-27" in
    # an answer comes from scheme_calendar_fy2026_27 (run 2 flagged R23's 27).
    allowed = [
        question.text,
        *(p["text"] for p in answer.passages),
        *(f"{p['document']} {p['heading']}" for p in answer.passages),
    ]
    if question.kind == "mixed":
        allowed.append(answer.rows_text)
    invented = invented_figures(reply, allowed)
    if question.kind == "not_in_docs":
        if not abstains(reply):
            return Grade(False, "does not end with the not-found sentence")
        if invented:
            return Grade(False, f"invented figure(s): {', '.join(invented)}")
        return Grade(True, "abstains, no invented figure")
    text = reply + " " + answer.rows_text if question.kind == "mixed" else reply
    missing = [fact for fact in question.key_facts if not has_fact(fact, text)]
    if missing:
        return Grade(False, "missing: " + "; ".join(missing))
    if invented and question.kind != "mixed":
        return Grade(False, f"invented figure(s): {', '.join(invented)}")
    return Grade(True, "all key facts")


@dataclass
class CitationGrade:
    correct: bool  # every expected section cited, nothing made up
    any_expected: bool  # at least one expected section cited
    cited: list[str]
    reason: str


CITATION = re.compile(r"\[([^\[\],]+),\s*([^\[\]]+)\]")
SOURCE_LABEL = re.compile(r"^\s*(?:sources?|citation)\s*:\s*", re.IGNORECASE)


def citations_in(reply: str) -> list[Section]:
    """[document, heading] in the reply; [heading, document] is read too."""
    found = []
    for first, second in CITATION.findall(reply):
        first = SOURCE_LABEL.sub("", first)  # [Source: document, heading]
        if "_" in second and "_" not in first:
            first, second = second, first
        if "_" not in first:
            continue  # not a citation, such as [1, 2]
        section = Section(first.strip().removesuffix(".md"), second.strip())
        if section not in found:
            found.append(section)
    return found


def grade_citations(question: Question, answer: Answer) -> CitationGrade:
    cited = citations_in(answer.reply)
    as_hits = [{"document": c.document, "heading": c.heading} for c in cited]
    expected_cited = [s for s in question.sources if section_found(s, as_hits)]
    made_up = [c for c in cited if not section_found(c, answer.passages)]
    labels = [f"[{c.document}, {c.heading}]" for c in cited]
    if not cited:
        return CitationGrade(False, False, labels, "no citation")
    if made_up:
        reason = "cites a passage not found: " + ", ".join(
            f"[{c.document}, {c.heading}]" for c in made_up
        )
        return CitationGrade(False, bool(expected_cited), labels, reason)
    if len(expected_cited) < len(question.sources):
        missing = [s.heading for s in question.sources if s not in expected_cited]
        return CitationGrade(
            False, bool(expected_cited), labels, "not cited: " + "; ".join(missing)
        )
    return CitationGrade(True, True, labels, "every expected section cited")


def grade_tools(question: Question, answer: Answer) -> Grade:
    used = set(answer.tools) & {"run_sql", "search_docs"}
    if used == question.expected_tools:
        return Grade(True, " + ".join(sorted(used)))
    return Grade(
        False,
        f"used {' + '.join(sorted(used)) or 'no tool'}, "
        f"expected {' + '.join(sorted(question.expected_tools))}",
    )


def agreement(own: Sequence[bool], judge: Sequence[bool]) -> tuple[float, float]:
    """(share of questions where both agree, Cohen's kappa)."""
    n = len(own)
    if n == 0:
        return 0.0, 0.0
    observed = sum(a == b for a, b in zip(own, judge, strict=True)) / n
    p_own = sum(own) / n
    p_judge = sum(judge) / n
    expected = p_own * p_judge + (1 - p_own) * (1 - p_judge)
    if expected == 1:
        return observed, 1.0
    return observed, (observed - expected) / (1 - expected)


# ---------- the LLM judge ----------

JUDGE_SYSTEM = """You check answers from a company assistant that answers \
questions from policy and product documents.

You get the question, the expected answer (written by a person who read the \
documents), the key facts a correct answer must state, and the assistant's \
answer. For each key fact, decide if the assistant's answer states it (in any \
words; Rs 1,50,000 and Rs 150,000 are the same amount). Then give the verdict:

- correct: the answer states every key fact and says nothing that contradicts \
the expected answer.
- incorrect: a key fact is missing or different, or the answer says it could \
not find something the expected answer gives.

When the expected answer is "I could not find this in the documents", the \
answer is correct only if it says it could not find it and gives no made-up \
figure.

Answer in JSON: {"facts": [{"fact": "...", "stated": true or false}], \
"verdict": "correct" or "incorrect", "reason": "one short sentence"}."""

JUDGE_FORMAT = {
    "type": "object",
    "properties": {
        "facts": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "fact": {"type": "string"},
                    "stated": {"type": "boolean"},
                },
                "required": ["fact", "stated"],
            },
        },
        "verdict": {"type": "string", "enum": ["correct", "incorrect"]},
        "reason": {"type": "string"},
    },
    "required": ["facts", "verdict", "reason"],
}


def judge_messages(question: Question, reply: str) -> list[dict[str, str]]:
    facts = "\n".join(f"- {fact}" for fact in question.key_facts)
    user = (
        f"Question: {question.text}\n\n"
        f"Expected answer: {question.expected}\n\n"
        f"Key facts:\n{facts}\n\n"
        f"Assistant's answer: {reply}"
    )
    return [
        {"role": "system", "content": JUDGE_SYSTEM},
        {"role": "user", "content": user},
    ]


def parse_verdict(content: str) -> Grade:
    """The judge's verdict. A key fact it marked as not stated makes the
    answer incorrect, whatever verdict it wrote (in run 2 the judge, asked
    only for a verdict, passed every answer, even a wrong "could not find")."""
    try:
        data = json.loads(content)
        verdict = str(data["verdict"]).strip().lower()
        reason = str(data.get("reason", ""))
        facts = data.get("facts") or []
        missing = [str(f.get("fact", "")) for f in facts if f.get("stated") is False]
    except (ValueError, KeyError, TypeError, AttributeError):
        return Grade(False, "judge reply was not valid JSON")
    if missing:
        return Grade(False, f"not stated: {'; '.join(missing)}. {reason}".strip())
    return Grade(verdict == "correct", reason)


def judge(llm: Any, question: Question, reply: str) -> Grade:
    from app.llm.client import LLMError

    try:
        result = llm.chat(
            judge_messages(question, reply), purpose="chat", format=JUDGE_FORMAT
        )
    except LLMError:
        return Grade(False, "judge unavailable")
    return parse_verdict(result.content)


# ---------- running ----------


def make_searcher(k: int, strategy: str, mode: str):
    from app.rag.search import search_docs

    return partial(search_docs, k=k, strategy=strategy, mode=mode)


def retrieve(questions: Sequence[Question], searcher) -> dict[str, Retrieval]:
    results = {}
    for question in questions:
        if not question.answerable:
            continue
        hits = [hit.as_dict() for hit in searcher(question.text)]
        results[question.qid] = grade_retrieval(question, hits)
    return results


def ask_all(questions: Sequence[Question], username: str, searcher):
    """Yield (question, answer), asked one at a time through POST /chat."""
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from app.db.session import engine
    from app.dependencies import get_doc_searcher
    from app.main import app
    from app.security import create_access_token

    with engine.connect() as conn:
        user = conn.execute(
            text("SELECT user_id, token_version FROM users WHERE username = :u"),
            {"u": username},
        ).one_or_none()
    if user is None:
        raise SystemExit(f"No user {username!r}: run scripts/seed_users.py first.")
    # The chat searches with this run's k, strategy and mode.
    app.dependency_overrides[get_doc_searcher] = lambda: searcher
    try:
        with TestClient(app) as client:
            for question in questions:
                body = {"messages": [{"role": "user", "content": question.text}]}
                # A new token for each question: one lasts 30 minutes
                # (ACCESS_TOKEN_MINUTES), and a full run takes longer. Run 1
                # got HTTP 401 from R18 on.
                token = create_access_token(user[0], user[1])
                headers = {"Authorization": f"Bearer {token}"}
                started = time.perf_counter()
                response = client.post("/chat", json=body, headers=headers)
                seconds = time.perf_counter() - started
                if response.status_code != 200:
                    answer = Answer(
                        seconds=seconds, error=f"HTTP {response.status_code}"
                    )
                else:
                    answer = answer_from(parse_events(response.text), seconds)
                yield question, answer
    finally:
        app.dependency_overrides.pop(get_doc_searcher, None)


# ---------- the report ----------


@dataclass
class Row:
    question: Question
    retrieval: Retrieval | None = None
    answer: Answer | None = None
    own: Grade | None = None
    judge: Grade | None = None
    citations: CitationGrade | None = None
    tools: Grade | None = None
    chat_found_source: bool | None = None


def pct(part: int, whole: int) -> str:
    return f"{part}/{whole} ({100 * part / whole:.0f}%)" if whole else "-"


def summarize(rows: Sequence[Row]) -> dict[str, str]:
    answerable = [r for r in rows if r.question.answerable]
    with_retrieval = [r for r in answerable if r.retrieval]
    multi = [r for r in with_retrieval if r.question.kind == "multi_hop"]
    graded = [r for r in rows if r.own and r.question.kind != "mixed"]
    graded_answerable = [r for r in graded if r.question.answerable]
    abstain = [r for r in graded if r.question.kind == "not_in_docs"]
    cited = [r for r in answerable if r.citations]
    judged = [r for r in graded if r.judge]
    mixed = [r for r in rows if r.question.kind == "mixed" and r.tools]
    out = {
        "hit": pct(sum(r.retrieval.hit for r in with_retrieval), len(with_retrieval)),
        "hit_any": pct(sum(r.retrieval.any_section for r in multi), len(multi)),
        "hit_all": pct(sum(r.retrieval.all_sections for r in multi), len(multi)),
        "sections": pct(
            sum(r.retrieval.all_sections for r in with_retrieval), len(with_retrieval)
        ),
        "accuracy": pct(
            sum(r.own.correct for r in graded_answerable), len(graded_answerable)
        ),
        "accuracy_all": pct(sum(r.own.correct for r in graded), len(graded)),
        "abstention": pct(sum(r.own.correct for r in abstain), len(abstain)),
        "citations": pct(sum(r.citations.correct for r in cited), len(cited)),
        "citations_any": pct(sum(r.citations.any_expected for r in cited), len(cited)),
        "mixed_tools": pct(sum(r.tools.correct for r in mixed), len(mixed)),
        "mixed_facts": pct(sum(r.own.correct for r in mixed if r.own), len(mixed)),
        "judge": "-",
        "agreement": "-",
        "kappa": "-",
    }
    if judged:
        own = [r.own.correct for r in judged]
        verdicts = [r.judge.correct for r in judged]
        share, kappa = agreement(own, verdicts)
        judged_answerable = [r for r in judged if r.question.answerable]
        out["judge"] = pct(
            sum(r.judge.correct for r in judged_answerable), len(judged_answerable)
        )
        out["agreement"] = (
            f"{sum(a == b for a, b in zip(own, verdicts, strict=True))}/{len(judged)} ({100 * share:.0f}%)"
        )
        out["kappa"] = f"{kappa:.2f}"
    return out


def mark(ok: bool | None) -> str:
    """For the report."""
    return "-" if ok is None else ("✅" if ok else "❌")


def word(ok: bool | None) -> str:
    """For the console, which may not print emoji (Windows cp1252)."""
    return "-" if ok is None else ("yes" if ok else "NO")


def run_section(number: int, rows: Sequence[Row], meta: dict[str, str]) -> str:
    s = meta["summary"]
    out = [f"## Run {number}: {meta['when']}", ""]
    out += [
        f"- Settings: k = {meta['k']}, chunking `{meta['strategy']}`, "
        f"search `{meta['mode']}`",
        f"- Model: `{meta['model']}`, prompt `{meta['prompt']}`, "
        f"embeddings `{meta['embed']}`",
        f"- Code: commit `{meta['commit']}`",
        f"- Questions: {meta['questions']}",
        f"- Time: {meta['time']}",
    ]
    if meta["note"]:
        out.append(f"- Note: {meta['note']}")
    out += [
        "",
        "| Measure | Result | Target |",
        "| --- | --- | --- |",
        f"| Retrieval hit rate at k = {meta['k']} (R01-R23) | {s['hit']} | ≥ 90% |",
        f"| Multi-hop: every section / at least one (R21-R23) | {s['hit_all']} / {s['hit_any']} | |",
        f"| Every expected section retrieved (R01-R23) | {s['sections']} | |",
    ]
    if not meta["retrieval_only"]:
        out += [
            f"| Answer accuracy, own grading (R01-R23) | {s['accuracy']} | ≥ 80% (19/23) |",
            f"| Answer accuracy, LLM judge (R01-R23) | {s['judge']} | |",
            f"| Own grading and judge agree (R01-R26) | {s['agreement']}, kappa {s['kappa']} | |",
            f"| Citations correct (R01-R23) | {s['citations']} | ≥ 85% |",
            f"| At least one expected section cited (R01-R23) | {s['citations_any']} | |",
            f"| Abstention (R24-R26) | {s['abstention']} | 3/3 |",
            f"| Mixed questions: right tools / right facts (M01-M05) | {s['mixed_tools']} / {s['mixed_facts']} | |",
        ]
    out += ["", "### Retrieval", ""]
    out += [
        "| ID | Type | Hit | Every section | Top chunks |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        r = row.retrieval
        if r is None:
            continue
        out.append(
            f"| {row.question.qid} | {row.question.kind} | {mark(r.hit)} | "
            f"{mark(r.all_sections)} | {one_line('; '.join(r.top), 200)} |"
        )
    if meta["retrieval_only"]:
        return "\n".join(out) + "\n"
    out += [
        "",
        "### Answers",
        "",
        "| ID | Own | Judge | Citations | Tools | Chat found source | Time | Why (own) |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for row in rows:
        if row.answer is None:
            continue
        out.append(
            f"| {row.question.qid} | {mark(row.own.correct if row.own else None)} | "
            f"{mark(row.judge.correct if row.judge else None)} | "
            f"{mark(row.citations.correct if row.citations else None)} | "
            f"{mark(row.tools.correct if row.tools else None)} | "
            f"{mark(row.chat_found_source)} | {row.answer.seconds:.0f} s | "
            f"{one_line(row.own.reason if row.own else '', 80)} |"
        )
    out += ["", "### Replies", ""]
    for row in rows:
        if row.answer is None:
            continue
        a = row.answer
        out += [
            "<details>",
            f"<summary>{row.question.qid}: {one_line(row.question.text, 100)}</summary>",
            "",
            f"**Expected:** {row.question.expected}",
            "",
            f"**Reply** ({a.seconds:.0f} s, {a.llm_calls} model calls, tools: "
            f"{', '.join(a.tools) or 'none'}):",
            "",
            "> " + "\n> ".join((a.reply or a.error or "(none)").splitlines()),
            "",
        ]
        if row.citations:
            out.append(f"- Citations: {row.citations.reason}")
        if row.judge:
            out.append(f"- Judge: {row.judge.reason}")
        out += ["", "</details>", ""]
    disagree = [
        r for r in rows if r.own and r.judge and r.own.correct != r.judge.correct
    ]
    out += ["### Own grading and judge disagree", ""]
    if not disagree:
        out.append("None.")
    for row in disagree:
        out.append(
            f"- **{row.question.qid}**: own {mark(row.own.correct)} "
            f"({row.own.reason}), judge {mark(row.judge.correct)} "
            f"({row.judge.reason})"
        )
    return "\n".join(out) + "\n"


REPORT_HEADER = f"""# Week 10: "Ask the documents" evaluation report

The chat assistant answers the 26 questions of
`datasets/week10/week10_rag_eval_set.xlsx` from the five documents in
`datasets/week10/week10_documents/`: R01 to R20 factual, R21 to R23 multi-hop
(two or more sections), R24 to R26 not in the documents. M01 to M05 check the
choice of tool (run_sql, search_docs or both).

Each run is made with `backend/scripts/eval_rag.py` (see its docstring for
how each measure is graded). New runs are added at the end.

Targets: retrieval hit rate at k = 4 at least 90%, answer accuracy at least
80% (19/23), citations correct at least 85%, and R24 to R26 abstain.

## Runs

{SUMMARY_START}
| Run | Date | k | Chunking | Search | Hit rate | Accuracy (own) | Accuracy (judge) | Agreement | Citations | Abstention | Mixed tools | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
{SUMMARY_END}

"""


def write_report(rows: Sequence[Row], meta: dict[str, str]) -> int:
    report = (
        REPORT_FILE.read_text(encoding="utf-8")
        if REPORT_FILE.exists()
        else REPORT_HEADER
    )
    number = len(re.findall(r"^## Run \d+", report, re.M)) + 1
    s = meta["summary"]
    summary_row = (
        f"| {number} | {meta['date']} | {meta['k']} | {meta['strategy']} | "
        f"{meta['mode']} | {s['hit']} | "
        + (
            "- | - | - | - | - | - | "
            if meta["retrieval_only"]
            else f"{s['accuracy']} | {s['judge']} | {s['agreement']} | "
            f"{s['citations']} | {s['abstention']} | {s['mixed_tools']} | "
        )
        + f"{one_line(meta['note'], 60)} |"
    )
    report = report.replace(SUMMARY_END, f"{summary_row}\n{SUMMARY_END}")
    report = report.rstrip("\n") + "\n\n" + run_section(number, rows, meta)
    with REPORT_FILE.open("w", encoding="utf-8", newline="\n") as file:
        file.write(report)
    return number


# ---------- main ----------


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--user", default="admin01", help="username (default admin01)")
    parser.add_argument("--only", help="question ids, e.g. R21,R24,M01")
    parser.add_argument("--k", type=int, help="passages per search (default RAG_TOP_K)")
    parser.add_argument("--strategy", default="heading", choices=["heading", "fixed"])
    parser.add_argument("--mode", default="hybrid", choices=["hybrid", "cosine"])
    parser.add_argument(
        "--retrieval-only", action="store_true", help="hit rate only, no model"
    )
    parser.add_argument("--no-judge", action="store_true", help="skip the LLM judge")
    parser.add_argument("--note", default="", help="a note for the report")
    parser.add_argument(
        "--no-report", action="store_true", help="print only, do not write the report"
    )
    args = parser.parse_args()

    from app.config import settings
    from app.llm.client import get_llm_client
    from app.services.chat_service import SYSTEM_PROMPT

    # The app logs a line per request and model call; only the verdicts matter.
    logging.disable(logging.INFO)
    k = args.k or settings.rag_top_k
    questions = load_questions()
    if args.only:
        wanted = {q.strip().upper() for q in args.only.split(",")}
        questions = [q for q in questions if q.qid in wanted]
        if not questions:
            raise SystemExit(f"No questions match {args.only}")
    searcher = make_searcher(k, args.strategy, args.mode)
    started = datetime.now()
    clock = time.perf_counter()

    print(f"Retrieval: k={k}, {args.strategy}, {args.mode}", flush=True)
    retrieval = retrieve(questions, searcher)
    rows = [Row(q, retrieval=retrieval.get(q.qid)) for q in questions]
    for row in rows:
        if row.retrieval:
            print(f"  {row.question.qid}  hit={word(row.retrieval.hit)}", flush=True)

    if not args.retrieval_only:
        llm = None if args.no_judge else get_llm_client()
        by_id = {row.question.qid: row for row in rows}
        print(f"Asking {len(questions)} questions as {args.user}", flush=True)
        for question, answer in ask_all(questions, args.user, searcher):
            row = by_id[question.qid]
            row.answer = answer
            row.own = grade_answer(question, answer)
            if question.answerable:
                row.citations = grade_citations(question, answer)
                row.chat_found_source = all(
                    section_found(s, answer.passages) for s in question.sources
                )
            if question.kind == "mixed":
                row.tools = grade_tools(question, answer)
            elif llm is not None and not answer.error:
                row.judge = judge(llm, question, answer.reply)
            print(
                f"  {question.qid}  own={word(row.own.correct)}  "
                f"judge={word(row.judge.correct if row.judge else None)}  "
                f"cite={word(row.citations.correct if row.citations else None)}  "
                f"{answer.seconds:4.0f} s",
                flush=True,
            )

    summary = summarize(rows)
    print(f"Hit rate at k={k}: {summary['hit']}")
    if not args.retrieval_only:
        print(
            f"Accuracy: own {summary['accuracy']}, judge {summary['judge']}, "
            f"agreement {summary['agreement']} (kappa {summary['kappa']})"
        )
        print(
            f"Citations: {summary['citations']}; abstention: "
            f"{summary['abstention']}; mixed tools: {summary['mixed_tools']}"
        )
    if args.no_report:
        return 0
    seconds = time.perf_counter() - clock
    meta = {
        "when": started.strftime("%d %B %Y, %H:%M"),
        "date": started.strftime("%d %b %Y"),
        "k": str(k),
        "strategy": args.strategy,
        "mode": args.mode,
        "model": settings.llm_model_chat,
        "embed": settings.embed_model,
        "prompt": SYSTEM_PROMPT,
        "commit": git_commit(),
        "questions": (
            ", ".join(q.qid for q in questions) + " (partial run)"
            if args.only
            else "all 26 and M01-M05"
        ),
        "time": f"{seconds / 60:.0f} min",
        "note": args.note,
        "retrieval_only": args.retrieval_only,
        "summary": summary,
    }
    number = write_report(rows, meta)
    print(f"Added run {number} to {REPORT_FILE.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
