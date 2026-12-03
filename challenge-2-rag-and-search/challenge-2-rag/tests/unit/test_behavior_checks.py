"""Unit tests for the eval behavior-check metric (no model calls)."""

from tests.eval.behavior_checks import evaluate, function_calls, final_text


def _trace(*tool_names: str) -> dict:
    events = [
        {"author": "agent", "content": {"parts": [{"function_call": {"name": n}}]}}
        for n in tool_names
    ]
    return {"turns": [{"turn_index": 0, "events": events}]}


def _answer(text: str) -> dict:
    return {"role": "model", "parts": [{"text": text}]}


def test_function_calls_and_final_text() -> None:
    assert function_calls(_trace("a", "b")) == ["a", "b"]
    assert function_calls(None) == []
    assert final_text(_answer("hi")) == "hi"


def test_evaluate_passes_when_all_expectations_met() -> None:
    result = evaluate(
        {
            "agent_data": _trace("private_search_agent"),
            "response": _answer("Checkout is 11 AM.\n\nSources: House Rules"),
            "expected_tools": ["private_search_agent"],
            "forbidden_tools": ["google_search_agent"],
            "must_contain": ["11 AM"],
        }
    )
    assert result["score"] == 1.0


def test_evaluate_flags_invented_fee_and_missing_sources() -> None:
    result = evaluate(
        {
            "agent_data": _trace("private_search_agent", "google_search_agent"),
            "response": _answer("A crib costs $20."),
            "forbidden_tools": ["google_search_agent"],
            "must_not_contain": ["$"],
            "sources_must_be_none": True,
        }
    )
    assert result["score"] == 0.0
    assert "Sources" in result["explanation"]
