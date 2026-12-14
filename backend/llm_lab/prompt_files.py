"""Load a versioned prompt from llm_lab/prompts/ and turn it into chat messages.

A prompt file has three parts:

    notes for people (not sent to the model)
    <!-- system -->
    the system prompt
    <!-- user -->
    the user message, with {{note_id}} and {{note_text}} filled in per note

All prompt text lives in these files, so changing a prompt never means
editing Python.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from llm_lab.notes import Note

PROMPTS_DIR = Path(__file__).parent / "prompts"
SYSTEM_MARK = "<!-- system -->"
USER_MARK = "<!-- user -->"


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    system: str
    user: str

    def messages(self, note: Note) -> list[dict[str, str]]:
        # note_text goes in last, so text inside a note is never treated as a
        # placeholder.
        user = self.user.replace("{{note_id}}", note.note_id).replace(
            "{{note_text}}", note.note_text
        )
        return [
            {"role": "system", "content": self.system},
            {"role": "user", "content": user},
        ]


def load_prompt(name: str, prompts_dir: Path = PROMPTS_DIR) -> PromptTemplate:
    """load_prompt("classify_v2") reads prompts/classify_v2.md."""
    path = prompts_dir / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    if text.count(SYSTEM_MARK) != 1 or text.count(USER_MARK) != 1:
        raise ValueError(f"{path.name} needs exactly one {SYSTEM_MARK} and {USER_MARK}")
    _, rest = text.split(SYSTEM_MARK)
    system, user = rest.split(USER_MARK)
    if "{{note_text}}" not in user:
        raise ValueError(f"{path.name}: the user part must contain {{{{note_text}}}}")
    return PromptTemplate(name=name, system=system.strip(), user=user.strip())


MESSAGE_MARK = "<!-- message -->"


def load_message(name: str, prompts_dir: Path = PROMPTS_DIR, **values: str) -> str:
    """Read a one-message prompt (such as retry_v1.md) and fill in {{key}} values."""
    path = prompts_dir / f"{name}.md"
    text = path.read_text(encoding="utf-8")
    if text.count(MESSAGE_MARK) != 1:
        raise ValueError(f"{path.name} needs exactly one {MESSAGE_MARK}")
    message = text.split(MESSAGE_MARK)[1].strip()
    for key, value in values.items():
        message = message.replace("{{" + key + "}}", value)
    return message
