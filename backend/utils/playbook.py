"""Agent playbook loading — user-editable thinking memory injected into system prompts."""

from __future__ import annotations

from pathlib import Path

PLAYBOOK_PATH = Path(__file__).resolve().parent.parent / "agent_playbook.txt"


def load_agent_playbook() -> str:
    """Load the user's editable playbook text file into agent context/memory."""
    try:
        if PLAYBOOK_PATH.is_file():
            return PLAYBOOK_PATH.read_text(encoding="utf-8").strip()
    except OSError:
        pass
    return ""


def with_playbook(system_prompt: str) -> str:
    """Append the playbook knowledge to an agent's system prompt if present."""
    playbook = load_agent_playbook()
    if not playbook:
        return system_prompt
    return (
        f"{system_prompt}\n\n"
        "=== USER PLAYBOOK & THINKING MEMORY (FOLLOW CLOSELY) ===\n"
        f"{playbook}\n"
        "=== END PLAYBOOK ==="
    )
