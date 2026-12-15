"""Read the app's prompts, which are kept as versioned files in app/llm/prompts/.

A prompt file starts with notes for people; only the text after the
`<!-- system -->` marker is sent to the model. `{{name}}` placeholders are
filled in when the prompt is used.

The schema notes for the SQL assistant (Week 9) live in docs/schema_for_llm.md,
so people can read them too. Only Part 1, between the `llm:start` and
`llm:end` markers, is sent to the model.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"
SYSTEM_MARK = "<!-- system -->"
# prompt_files.py -> llm/ -> app/ -> backend/ -> repo root
SCHEMA_NOTES = Path(__file__).resolve().parents[3] / "docs" / "schema_for_llm.md"
SCHEMA_START = "<!-- llm:start -->"
SCHEMA_END = "<!-- llm:end -->"


@lru_cache
def _system_text(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    if text.count(SYSTEM_MARK) != 1:
        raise ValueError(f"{path.name} needs exactly one {SYSTEM_MARK}")
    return text.split(SYSTEM_MARK)[1].strip()


@lru_cache
def load_schema_notes(path: Path = SCHEMA_NOTES) -> str:
    """Part 1 of the schema notes: the text between the llm markers."""
    text = path.read_text(encoding="utf-8")
    if text.count(SCHEMA_START) != 1 or text.count(SCHEMA_END) != 1:
        raise ValueError(f"{path.name} needs one {SCHEMA_START} and one {SCHEMA_END}")
    return text.split(SCHEMA_START)[1].split(SCHEMA_END)[0].strip()


def load_system_prompt(name: str, **values: str) -> str:
    """The system prompt from prompts/<name>.md with every {{key}} filled in."""
    prompt = _system_text(name)
    for key, value in values.items():
        prompt = prompt.replace("{{" + key + "}}", value)
    if "{{" in prompt:
        raise ValueError(f"{name}.md has a placeholder that was not filled in")
    return prompt
