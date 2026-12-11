"""Read the Week 8 practice sheet: the 40 notes, the allowed values and the SKUs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import openpyxl

from app.config import REPO_ROOT

SHEET_PATH = REPO_ROOT / "datasets" / "week08" / "week08_prompt_practice.xlsx"


@dataclass(frozen=True)
class Note:
    note_id: str
    source: str
    region: str
    note_text: str


def _rows(sheet: str, path: Path) -> list[dict[str, Any]]:
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        rows = wb[sheet].iter_rows(values_only=True)
        header = [str(h) for h in next(rows)]
        return [
            dict(zip(header, row, strict=True))
            for row in rows
            if any(value is not None for value in row)
        ]
    finally:
        wb.close()


def load_notes(path: Path = SHEET_PATH) -> list[Note]:
    return [
        Note(
            note_id=str(r["note_id"]).strip(),
            source=str(r["source"]).strip(),
            region=str(r["region"]).strip(),
            note_text=str(r["note_text"]).strip(),
        )
        for r in _rows("notes", path)
    ]


def load_allowed_values(path: Path = SHEET_PATH) -> dict[str, list[str]]:
    """{"category": [...], "sentiment": [...], "urgency": [...]}, in sheet order."""
    allowed: dict[str, list[str]] = {}
    for r in _rows("allowed_values", path):
        allowed.setdefault(str(r["field"]).strip(), []).append(str(r["value"]).strip())
    return allowed


def load_sku_codes(path: Path = SHEET_PATH) -> list[str]:
    return [str(r["sku_code"]).strip() for r in _rows("skus", path)]
