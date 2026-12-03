"""Code metric: routing, answer content and source-line checks for the concierge.

Each eval case carries optional expectation fields next to its prompt:

- expected_tools: tools that must be called (any order)
- expected_first_tool: the tool that must be called first
- forbidden_tools: tools that must not be called
- must_contain: strings that must all appear in the final answer
- must_contain_any: at least one of these strings must appear
- must_not_contain: strings that must not appear (case-insensitive)
- sources_must_be_none: the answer must end with "Sources: none"

Every answer must also contain a "Sources:" line. The score is the fraction of
applicable checks that pass.
"""

import re
from typing import Any


def function_calls(agent_data: dict[str, Any] | None) -> list[str]:
    """Return tool names called in the trace, in order."""
    names: list[str] = []
    for turn in (agent_data or {}).get("turns", []):
        for event in turn.get("events", []):
            for part in (event.get("content") or {}).get("parts", []) or []:
                call = part.get("function_call") or part.get("functionCall")
                if call and call.get("name"):
                    names.append(call["name"])
    return names


def final_text(response: Any) -> str:
    """Join the text parts of a response Content (or pass a string through)."""
    if isinstance(response, str):
        return response
    parts = (response or {}).get("parts", []) or []
    return "".join(p.get("text", "") for p in parts if isinstance(p, dict))


def _sources_line(text: str) -> str | None:
    """Return the last line that starts with 'Sources:', if any."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    matches = [ln for ln in lines if re.match(r"^\W*sources\s*:", ln, re.I)]
    return matches[-1] if matches else None


def run_checks(instance: dict[str, Any]) -> list[tuple[str, bool]]:
    """Run every applicable check and return (description, passed) pairs."""
    calls = function_calls(instance.get("agent_data"))
    text = final_text(instance.get("response"))
    lowered = text.lower()
    checks: list[tuple[str, bool]] = []

    for tool in instance.get("expected_tools") or []:
        checks.append((f"called {tool}", tool in calls))
    if first := instance.get("expected_first_tool"):
        checks.append((f"{first} called first", bool(calls) and calls[0] == first))
    for tool in instance.get("forbidden_tools") or []:
        checks.append((f"did not call {tool}", tool not in calls))
    for needle in instance.get("must_contain") or []:
        checks.append((f"answer contains {needle!r}", needle.lower() in lowered))
    if any_of := instance.get("must_contain_any"):
        checks.append(
            (f"answer contains one of {any_of}", any(s.lower() in lowered for s in any_of))
        )
    for needle in instance.get("must_not_contain") or []:
        checks.append((f"answer omits {needle!r}", needle.lower() not in lowered))

    sources = _sources_line(text)
    checks.append(("answer has a Sources line", sources is not None))
    if instance.get("sources_must_be_none"):
        checks.append(
            ("Sources line is 'none'", bool(sources) and "none" in sources.lower())
        )
    return checks


def evaluate(instance: dict[str, Any]) -> dict[str, Any]:
    """Score one case as the fraction of checks passed, with failures listed."""
    checks = run_checks(instance)
    failed = [desc for desc, ok in checks if not ok]
    score = (len(checks) - len(failed)) / len(checks)
    explanation = "all checks passed" if not failed else "failed: " + "; ".join(failed)
    return {"score": score, "explanation": explanation}
