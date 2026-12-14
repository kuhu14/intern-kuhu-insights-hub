"""Make the blank sheet for labelling 10 notes yourself (Week 8, Task 4).

From backend/:

    python -m llm_lab.my_labels

It writes docs/week08-my-labels.csv with the 10 chosen notes and empty label
columns, then prints each note with the allowed values and the SKU list, so
you can fill the sheet in without opening any model output. It never reads the
results folder, and it will not overwrite a sheet that already exists.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from app.config import REPO_ROOT
from llm_lab.notes import SHEET_PATH, _rows, load_notes

MY_LABELS_PATH = REPO_ROOT / "docs" / "week08-my-labels.csv"

# A spread across the 40 notes, including both prompt-injection notes (N011, N035).
CHOSEN_NOTES = [
    "N001",
    "N005",
    "N009",
    "N011",
    "N015",
    "N020",
    "N025",
    "N030",
    "N035",
    "N040",
]
LABEL_FIELDS = [
    "note_id",
    "category",
    "sentiment",
    "urgency",
    "sku_codes",
    "note_text",
]


def write_blank_sheet(path: Path, note_ids: list[str]) -> None:
    notes = {n.note_id: n for n in load_notes()}
    missing = [i for i in note_ids if i not in notes]
    if missing:
        raise ValueError(f"not in the practice sheet: {missing}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=LABEL_FIELDS)
        writer.writeheader()
        for note_id in note_ids:
            writer.writerow({"note_id": note_id, "note_text": notes[note_id].note_text})


def print_guide(note_ids: list[str]) -> None:
    notes = {n.note_id: n for n in load_notes()}
    print("ALLOWED VALUES")
    for r in _rows("allowed_values", SHEET_PATH):
        print(f"  {r['field']:<9} {r['value']:<20} {r['definition']}")
    print("\nSKUS (write the codes, separated by ;  leave empty if none)")
    for r in _rows("skus", SHEET_PATH):
        print(f"  {r['sku_code']}  {r['sku_name']}  ({r['brand']})")
    print("\nNOTES TO LABEL")
    for note_id in note_ids:
        note = notes[note_id]
        print(f"\n{note_id} ({note.source}, {note.region})\n  {note.note_text}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=MY_LABELS_PATH)
    parser.add_argument(
        "--guide-only", action="store_true", help="only print the notes and values"
    )
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")  # the notes contain the rupee sign

    if not args.guide_only:
        if args.out.exists():
            print(f"{args.out} already exists; not overwriting your labels.")
            print("Use --guide-only to print the notes again.")
            return 1
        write_blank_sheet(args.out, CHOSEN_NOTES)
        print(f"Wrote {args.out}: fill in category, sentiment, urgency, sku_codes\n")
    print_guide(CHOSEN_NOTES)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
