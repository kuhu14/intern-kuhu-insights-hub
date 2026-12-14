"""Run the four labelling tasks on the Week 8 notes with one prompt version.

From backend/, with Ollama running:

    python -m llm_lab.run_labels --prompt classify_v1
    python -m llm_lab.run_labels --prompt classify_v2
    python -m llm_lab.run_labels --prompt classify_v2 --limit 3   # quick try

Every reply is structured output: the JSON schema of llm_lab.schema.NoteLabels
is passed to Ollama's `format` parameter, then the reply is validated with
Pydantic. If validation fails, the model gets one retry (prompts/retry_v1.md);
if that fails too, the note is recorded as failed. Failures are counted in the
summary, never hidden or dropped.

Each run writes three files to llm_lab/results/:

    <prompt>.jsonl         one line per note: labels, raw reply, errors, tokens, time
    <prompt>.csv           one row per note: the labels, for comparing
    <prompt>_summary.json  totals, failures, retries, tokens and minutes per 1,000 notes

The progress lines show only ok/failed, tokens and time, not the labels, so
you can label your own 10 notes before seeing what the model said.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import platform
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app.llm.client import LLMClient, LLMError, get_llm_client
from llm_lab.notes import Note, load_allowed_values, load_notes, load_sku_codes
from llm_lab.prompt_files import PromptTemplate, load_message, load_prompt
from llm_lab.schema import (
    LABEL_SCHEMA,
    NoteLabels,
    check_against_sheet,
    describe_errors,
)

logger = logging.getLogger(__name__)

RESULTS_DIR = Path(__file__).parent / "results"
RETRY_PROMPT = "retry_v1"
MAX_ATTEMPTS = 2  # the first try plus one retry
CSV_FIELDS = [
    "note_id",
    "category",
    "sentiment",
    "urgency",
    "sku_codes",
    "ok",
    "retried",
    "error",
]


def check_reply(raw: str, note: Note) -> tuple[NoteLabels | None, str]:
    """Validate one reply: (labels, "") if it is good, else (None, what is wrong)."""
    try:
        labels = NoteLabels.model_validate_json(raw)
    except ValidationError as exc:  # also covers text that is not JSON at all
        return None, describe_errors(exc)
    if labels.note_id != note.note_id:
        return None, f"note_id: expected {note.note_id}, got {labels.note_id}"
    return labels, ""


def label_note(
    client: LLMClient,
    prompt: PromptTemplate,
    note: Note,
    retry_prompt: str = RETRY_PROMPT,
) -> dict[str, Any]:
    """Label one note and return a record of what happened.

    A failure is recorded in the record, never raised, so one bad note does not
    stop the run and every failure is counted.
    """
    record: dict[str, Any] = {
        "note_id": note.note_id,
        "ok": False,
        "labels": None,
        "error": "",
        "validation_errors": [],
        "retried": False,
        "raw": "",
        "input_tokens": 0,
        "output_tokens": 0,
        "duration_ms": 0,
        "llm_calls": 0,
    }
    messages = prompt.messages(note)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = client.chat(messages, purpose="label", format=LABEL_SCHEMA)
        except LLMError as exc:
            record["error"] = f"llm_error: {exc}"
            return record

        record["raw"] = result.content
        record["input_tokens"] += result.input_tokens
        record["output_tokens"] += result.output_tokens
        record["duration_ms"] += round(result.duration_ms)
        record["llm_calls"] += 1

        labels, problem = check_reply(result.content, note)
        if labels is not None:
            record.update(ok=True, labels=labels.model_dump(), error="")
            return record

        logger.warning(
            "validation_failed note_id=%s attempt=%d errors=%s",
            note.note_id,
            attempt,
            problem,
        )
        record["validation_errors"].append(problem)
        record["error"] = f"invalid: {problem}"
        if attempt < MAX_ATTEMPTS:
            # Show the model its own reply and what was wrong with it. Resending
            # the same messages would not help: temperature 0 repeats itself.
            record["retried"] = True
            messages = [
                *messages,
                {"role": "assistant", "content": result.content},
                {
                    "role": "user",
                    "content": load_message(retry_prompt, errors=problem),
                },
            ]
    return record


def _csv_row(record: dict[str, Any]) -> dict[str, Any]:
    labels = record["labels"] or {}
    return {
        "note_id": record["note_id"],
        "category": labels.get("category", ""),
        "sentiment": labels.get("sentiment", ""),
        "urgency": labels.get("urgency", ""),
        "sku_codes": ";".join(labels.get("sku_codes", [])),
        "ok": record["ok"],
        "retried": record["retried"],
        "error": record["error"],
    }


def summarise(
    records: list[dict[str, Any]], prompt: str, model: str, wall_seconds: float
) -> dict[str, Any]:
    n = len(records)
    input_tokens = sum(r["input_tokens"] for r in records)
    output_tokens = sum(r["output_tokens"] for r in records)
    model_ms = sum(r["duration_ms"] for r in records)
    per_1000 = 1000 / n if n else 0
    return {
        "prompt": prompt,
        "model": model,
        "run_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "machine": platform.platform(),
        "notes": n,
        "ok": sum(r["ok"] for r in records),
        "failed": sum(not r["ok"] for r in records),
        "failed_note_ids": [r["note_id"] for r in records if not r["ok"]],
        "failure_reasons": {r["note_id"]: r["error"] for r in records if not r["ok"]},
        "retried": sum(r["retried"] for r in records),
        "fixed_by_retry": sum(r["retried"] and r["ok"] for r in records),
        "llm_calls": sum(r["llm_calls"] for r in records),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "avg_input_tokens_per_note": round(input_tokens / n, 1) if n else 0,
        "avg_output_tokens_per_note": round(output_tokens / n, 1) if n else 0,
        "avg_seconds_per_note": round(model_ms / n / 1000, 2) if n else 0,
        "wall_seconds": round(wall_seconds, 1),
        "input_tokens_per_1000_notes": round(input_tokens * per_1000),
        "output_tokens_per_1000_notes": round(output_tokens * per_1000),
        "minutes_per_1000_notes": round(model_ms * per_1000 / 60000, 1),
    }


def write_results(
    records: list[dict[str, Any]], summary: dict[str, Any], out_dir: Path
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    name = summary["prompt"]
    with (out_dir / f"{name}.jsonl").open("w", encoding="utf-8") as f:
        for record in records:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    with (out_dir / f"{name}.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(_csv_row(r) for r in records)
    (out_dir / f"{name}_summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompt", required=True, help="e.g. classify_v1")
    parser.add_argument("--limit", type=int, help="only the first N notes")
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # one line per call is enough

    problems = check_against_sheet(load_allowed_values(), load_sku_codes())
    if problems:
        print("llm_lab/schema.py does not match the practice sheet:", *problems)
        return 1

    prompt = load_prompt(args.prompt)
    notes = load_notes()[: args.limit]
    client = get_llm_client()
    model = client.model_for("label")
    print(f"Labelling {len(notes)} notes with {prompt.name} on {model}")

    # The first call loads the model into memory and reads the long system
    # prompt once (Ollama then reuses it). Do that before the clock starts, so
    # the per-note times show steady running. The warm-up time is reported apart.
    warm_started = time.perf_counter()
    try:
        client.chat(
            [
                {"role": "system", "content": prompt.system},
                {"role": "user", "content": "ok"},
            ],
            purpose="label",
            options={"num_predict": 1},
        )
    except LLMError as exc:
        print(f"Warm-up failed, is Ollama running? {exc}")
        return 1
    warmup_seconds = time.perf_counter() - warm_started
    print(f"Warm-up (model load) took {warmup_seconds:.1f}s, not counted below")

    records = []
    started = time.perf_counter()
    for i, note in enumerate(notes, start=1):
        record = label_note(client, prompt, note)
        records.append(record)
        status = "ok" if record["ok"] else f"FAILED ({record['error'][:60]})"
        if record["retried"]:
            status += " after retry"
        print(
            f"[{i:>2}/{len(notes)}] {note.note_id} {status}  "
            f"{record['input_tokens']}+{record['output_tokens']} tokens  "
            f"{record['duration_ms'] / 1000:.1f}s"
        )

    summary = summarise(records, prompt.name, model, time.perf_counter() - started)
    summary["warmup_seconds"] = round(warmup_seconds, 1)
    write_results(records, summary, args.results_dir)
    print(
        f"\nDone: {summary['ok']} ok, {summary['failed']} failed, "
        f"{summary['retried']} retried ({summary['fixed_by_retry']} fixed by the "
        f"retry). {summary['minutes_per_1000_notes']} min and "
        f"{summary['input_tokens_per_1000_notes']}+"
        f"{summary['output_tokens_per_1000_notes']} tokens per 1,000 notes. "
        f"Results in {args.results_dir}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
