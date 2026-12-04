"""Unit tests for dataset validation. No model calls."""

import json
from pathlib import Path

import pytest

from scripts.dataset import (
    CATEGORIES,
    HELDOUT_MIX,
    TUNING_MIX,
    category_of,
    validate_dataset,
)

ROOT = Path(__file__).resolve().parents[2]


def _case(case_id: str, prompt: str = "q", rubrics: int = 2) -> dict:
    return {
        "eval_case_id": case_id,
        "prompt": {"role": "user", "parts": [{"text": prompt}]},
        "reference": {"response": {"role": "model", "parts": [{"text": "a"}]}},
        "context": "policy text",
        "rubric_groups": {
            "case_criteria": {
                "rubrics": [
                    {
                        "rubric_id": f"r{i}",
                        "content": {"property": {"description": f"criterion {i}"}},
                    }
                    for i in range(rubrics)
                ]
            }
        },
    }


def _dataset(mix: dict[str, int]) -> dict:
    cases = [
        _case(f"{cat}-{n:02d}", prompt=f"{cat} {n}")
        for cat, count in mix.items()
        for n in range(1, count + 1)
    ]
    return {"eval_cases": cases}


def test_category_of_parses_prefix() -> None:
    assert category_of("edge-03") == "edge"
    assert category_of("nopolicy-12") == "nopolicy"


def test_category_of_rejects_unknown_prefix() -> None:
    with pytest.raises(ValueError, match="bogus"):
        category_of("bogus-01")


def test_validate_flags_wrong_counts() -> None:
    data = _dataset(HELDOUT_MIX)
    data["eval_cases"].pop()
    problems = validate_dataset(data, HELDOUT_MIX)
    assert any("count" in p for p in problems)


def test_validate_flags_missing_reference_rubrics_or_context() -> None:
    data = _dataset(HELDOUT_MIX)
    del data["eval_cases"][0]["reference"]
    del data["eval_cases"][1]["context"]
    data["eval_cases"][2]["rubric_groups"]["case_criteria"]["rubrics"] = []
    problems = " ".join(validate_dataset(data, HELDOUT_MIX))
    assert "reference" in problems
    assert "context" in problems
    assert "rubric" in problems


def test_validate_flags_duplicate_ids() -> None:
    data = _dataset(HELDOUT_MIX)
    data["eval_cases"][1]["eval_case_id"] = data["eval_cases"][0]["eval_case_id"]
    assert any("duplicate" in p for p in validate_dataset(data, HELDOUT_MIX))


def test_validate_accepts_good_dataset() -> None:
    assert validate_dataset(_dataset(TUNING_MIX), TUNING_MIX) == []
    assert set(TUNING_MIX) == set(CATEGORIES) == set(HELDOUT_MIX)


def _load(name: str) -> dict:
    return json.loads((ROOT / "evals" / name).read_text(encoding="utf-8"))


def test_committed_tuning_set_matches_mix() -> None:
    assert validate_dataset(_load("capitals-tuning.json"), TUNING_MIX) == []


def test_committed_heldout_set_matches_mix() -> None:
    assert validate_dataset(_load("capitals-heldout.json"), HELDOUT_MIX) == []


def _prompts(data: dict) -> set[str]:
    return {c["prompt"]["parts"][0]["text"].strip().lower() for c in data["eval_cases"]}


def test_tuning_and_heldout_share_no_prompts() -> None:
    shared = _prompts(_load("capitals-tuning.json")) & _prompts(
        _load("capitals-heldout.json")
    )
    assert not shared
