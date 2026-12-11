"""Compare the model's labels (v1 and v2) with your own 10 labels (Week 8, Task 4).

From backend/, after docs/week08-my-labels.csv is filled in and committed:

    python -m llm_lab.compare_labels

Agreement is the share of your 10 notes where the model gave the same value.
A note the model failed on counts as a disagreement, never skipped. SKUs agree
only when the model found exactly the same set of codes as you.

It prints a table and writes llm_lab/results/agreement.md and agreement.json.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from llm_lab.my_labels import MY_LABELS_PATH
from llm_lab.run_labels import RESULTS_DIR
from llm_lab.schema import NoteLabels, describe_errors

PROMPTS = ["classify_v1", "classify_v2"]
FIELDS = ["category", "sentiment", "urgency", "sku_codes"]


def load_my_labels(path: Path) -> dict[str, dict[str, Any]]:
    """Read and check your labels: every value must be an allowed one."""
    labels: dict[str, dict[str, Any]] = {}
    problems = []
    with path.open(encoding="utf-8-sig", newline="") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            note_id = (row.get("note_id") or "").strip()
            raw_skus = (row.get("sku_codes") or "").replace(",", ";")
            data = {
                "note_id": note_id,
                "category": (row.get("category") or "").strip(),
                "sentiment": (row.get("sentiment") or "").strip(),
                "urgency": (row.get("urgency") or "").strip(),
                "sku_codes": [s.strip() for s in raw_skus.split(";") if s.strip()],
            }
            empty = [k for k in ("category", "sentiment", "urgency") if not data[k]]
            if empty:
                problems.append(f"line {line} ({note_id}): empty {', '.join(empty)}")
                continue
            try:
                checked = NoteLabels.model_validate(data)
            except ValidationError as exc:
                problems.append(f"line {line} ({note_id}): {describe_errors(exc)}")
                continue
            if note_id in labels:
                problems.append(f"line {line}: {note_id} is labelled twice")
            labels[note_id] = checked.model_dump()
    if problems:
        raise ValueError("Fix these in your labels file:\n  " + "\n  ".join(problems))
    if len(labels) != 10:
        raise ValueError(f"Expected 10 labelled notes, found {len(labels)}")
    return labels


def load_model_labels(path: Path) -> dict[str, dict[str, Any] | None]:
    """{note_id: labels, or None if the model failed on that note}."""
    out: dict[str, dict[str, Any] | None] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            record = json.loads(line)
            out[record["note_id"]] = record["labels"] if record["ok"] else None
    return out


def same(field: str, mine: dict[str, Any], model: dict[str, Any] | None) -> bool:
    if model is None:
        return False
    if field == "sku_codes":
        return set(mine["sku_codes"]) == set(model["sku_codes"])
    return mine[field] == model[field]


def compare(
    mine: dict[str, dict[str, Any]], model: dict[str, dict[str, Any] | None]
) -> dict[str, Any]:
    missing = [note_id for note_id in mine if note_id not in model]
    if missing:
        raise ValueError(f"the model results have no line for {missing}")
    n = len(mine)
    agreement = {}
    for field in FIELDS:
        hits = sum(same(field, mine[i], model[i]) for i in mine)
        agreement[field] = {"agree": hits, "of": n, "percent": round(100 * hits / n)}
    disagreements = [
        {
            "note_id": i,
            "field": field,
            "mine": mine[i][field],
            "model": None if model[i] is None else model[i][field],
        }
        for i in mine
        for field in FIELDS
        if not same(field, mine[i], model[i])
    ]
    failed = [i for i in mine if model[i] is None]
    return {"agreement": agreement, "failed": failed, "disagreements": disagreements}


def _show(value: Any) -> str:
    if value is None:
        return "(failed)"
    if isinstance(value, list):
        return ";".join(value) or "(none)"
    return str(value)


def to_markdown(report: dict[str, dict[str, Any]]) -> str:
    lines = [
        "| Field | " + " | ".join(report) + " |",
        "|---|" + "---|" * len(report),
    ]
    for field in FIELDS:
        cells = [
            f"{r['agreement'][field]['agree']}/{r['agreement'][field]['of']} "
            f"({r['agreement'][field]['percent']}%)"
            for r in report.values()
        ]
        lines.append(f"| {field} | " + " | ".join(cells) + " |")
    for prompt, r in report.items():
        lines += ["", f"**{prompt} disagreements** (mine -> model):", ""]
        lines += [
            f"- {d['note_id']} {d['field']}: {_show(d['mine'])} -> {_show(d['model'])}"
            for d in r["disagreements"]
        ] or ["- none"]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--labels", type=Path, default=MY_LABELS_PATH)
    parser.add_argument("--results-dir", type=Path, default=RESULTS_DIR)
    args = parser.parse_args(argv)

    try:
        mine = load_my_labels(args.labels)
        report = {
            prompt: compare(
                mine, load_model_labels(args.results_dir / f"{prompt}.jsonl")
            )
            for prompt in PROMPTS
        }
    except (OSError, ValueError) as exc:
        print(exc)
        return 1

    markdown = to_markdown(report)
    print(markdown)
    (args.results_dir / "agreement.md").write_text(markdown, encoding="utf-8")
    (args.results_dir / "agreement.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    v1, v2 = (report[p]["agreement"] for p in PROMPTS)
    main_fields = ["category", "sentiment", "urgency"]
    total_v1 = sum(v1[f]["agree"] for f in main_fields)
    total_v2 = sum(v2[f]["agree"] for f in main_fields)
    verdict = "v2 >= v1" if total_v2 >= total_v1 else "v2 < v1 (look at why)"
    print(
        f"Category+sentiment+urgency matches: v1 {total_v1}, v2 {total_v2}: {verdict}"
    )
    print(f"Written to {args.results_dir / 'agreement.md'} and agreement.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
