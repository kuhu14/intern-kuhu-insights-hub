"""Read the app's prompts, which are kept as versioned files in app/llm/prompts/.

A prompt file starts with notes for people; only the text after the
`<!-- system -->` marker is sent to the model. `{{name}}` placeholders are
filled in when the prompt is used.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"
SYSTEM_MARK = "<!-- system -->"


@lru_cache
def _system_text(name: str) -> str:
    path = PROMPTS_DIR / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    if text.count(SYSTEM_MARK) != 1:
        raise ValueError(f"{path.name} needs exactly one {SYSTEM_MARK}")
    return text.split(SYSTEM_MARK)[1].strip()


def load_system_prompt(name: str, **values: str) -> str:
    """The system prompt from prompts/<name>.md with every {{key}} filled in."""
    prompt = _system_text(name)
    for key, value in values.items():
        prompt = prompt.replace("{{" + key + "}}", value)
    if "{{" in prompt:
        raise ValueError(f"{name}.md has a placeholder that was not filled in")
    return prompt
