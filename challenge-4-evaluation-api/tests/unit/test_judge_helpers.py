"""Unit tests for the pure helpers of the local judge. No model calls."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "evals" / "judges"))

import judge_common as jc  # noqa: E402


def test_text_of_handles_content_candidate_list_and_none() -> None:
    content = {"role": "model", "parts": [{"text": "a"}, {"text": "b"}]}
    assert jc.text_of(content) == "ab"
    assert jc.text_of({"response": content}) == "ab"
    assert jc.text_of([content, content]) == "ab\nab"
    assert jc.text_of(None) == ""


def test_prompt_counts_rubrics_and_includes_reply() -> None:
    instance = {
        "prompt": {"parts": [{"text": "question"}]},
        "reference": {"response": {"parts": [{"text": "ref"}]}},
        "context": "policy",
        "responses": [{"response": {"parts": [{"text": "the reply"}]}}],
        "rubric_groups": {
            "case_criteria": {
                "rubrics": [
                    {"content": {"property": {"description": "claim one"}}},
                    {"content": {"property": {"description": "claim two"}}},
                ]
            }
        },
    }
    prompt = jc._build_prompt(instance)
    assert "the reply" in prompt
    assert "claim two" in prompt
    assert "divided by\n   2" in prompt


def test_judge_api_key_selects_gemini_api_client(monkeypatch) -> None:
    monkeypatch.setenv("JUDGE_API_KEY", "test-key")
    jc._local.client = None
    client = jc._client()
    assert client._api_client.vertexai is False
    jc._local.client = None
