"""Unit tests for instruction loading and the v4 prompt."""

import re

from app.agent import POLICIES_PATH, load_instruction, root_agent


def _box_office_line() -> str:
    """Return the Contact section's box office line from the policy file."""
    text = POLICIES_PATH.read_text(encoding="utf-8")
    match = re.search(r"^Box office line: .+$", text, flags=re.MULTILINE)
    assert match, "policies.md has no box office line"
    return match.group(0)


def test_instruction_contains_prompt_and_policies() -> None:
    """Happy path: the instruction holds the v4 rules and the policy text."""
    instruction = load_instruction()
    assert "Most important rule" in instruction
    assert "## 1. Ticket exchanges" in instruction
    assert root_agent.instruction == instruction


def test_prompt_examples_copy_box_office_line_exactly() -> None:
    """Edge case: every box office line in the worked examples matches the policy."""
    line = _box_office_line()
    instruction = load_instruction()
    prompt_only = instruction.split("## Contact", 1)[0]
    occurrences = re.findall(r"^Box office line: .+$", prompt_only, flags=re.MULTILINE)
    assert len(occurrences) >= 2
    assert all(found == line for found in occurrences)
