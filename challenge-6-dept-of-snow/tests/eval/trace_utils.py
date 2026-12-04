"""Helpers that read an eval trace and the expectations stored with each case.

Used by the code metrics in this folder. Pure functions, no network calls.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

DATASET = Path(__file__).parent / "datasets" / "ads-dataset.json"
SPECIALISTS = ("field_dispatch", "road_status", "public_comms")


def _events(instance: dict[str, Any]) -> list[dict[str, Any]]:
    """Flatten every event of every turn in a trace."""
    turns = (instance.get("agent_data") or {}).get("turns", [])
    return [e for t in turns for e in (t.get("events") or [])]


def _parts(event: dict[str, Any]) -> list[dict[str, Any]]:
    """Return an event's content parts."""
    return (event.get("content") or {}).get("parts") or []


def function_calls(instance: dict[str, Any]) -> list[dict[str, Any]]:
    """Return every function call in the trace as ``{"name", "args"}`` dicts."""
    calls = []
    for event in _events(instance):
        for part in _parts(event):
            call = part.get("function_call") or part.get("functionCall")
            if call:
                calls.append({"name": call.get("name", ""), "args": call.get("args") or {}})
    return calls


def tool_names(instance: dict[str, Any]) -> list[str]:
    """Return the names of all function calls, in order."""
    return [c["name"] for c in function_calls(instance)]


def transfers(instance: dict[str, Any]) -> list[str]:
    """Return the agent names passed to ``transfer_to_agent``, in order."""
    return [
        str(c["args"].get("agent_name", ""))
        for c in function_calls(instance)
        if c["name"] == "transfer_to_agent"
    ]


def final_text(instance: dict[str, Any]) -> str:
    """Return the agent's final reply as plain text."""
    response = instance.get("response")
    if not response:
        candidates = instance.get("responses") or []
        response = (candidates[0].get("response") if candidates else None) or {}
    if isinstance(response, str):
        return response
    return "".join(p.get("text", "") for p in response.get("parts") or [])


def prompt_text(instance: dict[str, Any]) -> str:
    """Return the user prompt as plain text."""
    prompt = instance.get("prompt") or ""
    if isinstance(prompt, str):
        return prompt
    return "".join(p.get("text", "") for p in prompt.get("parts") or [])


def expectations(instance: dict[str, Any]) -> dict[str, Any]:
    """Return ``expected_agent``, ``expected_tools`` and ``forbidden_tools``.

    Reads them from the instance when the eval service passes case fields
    through, and otherwise looks the case up in the dataset by prompt text.
    """
    if "expected_agent" in instance:
        return {
            "expected_agent": instance["expected_agent"],
            "expected_tools": instance.get("expected_tools") or [],
            "forbidden_tools": instance.get("forbidden_tools") or [],
        }
    wanted = prompt_text(instance).strip()
    for case in json.loads(DATASET.read_text())["eval_cases"]:
        text = "".join(p["text"] for p in case["prompt"]["parts"]).strip()
        if text == wanted:
            return {
                "expected_agent": case["expected_agent"],
                "expected_tools": case["expected_tools"],
                "forbidden_tools": case["forbidden_tools"],
            }
    raise KeyError(f"No expectations found for prompt: {wanted!r}")
