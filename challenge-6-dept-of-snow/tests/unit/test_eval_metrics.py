"""Unit tests for the eval code metrics and the judge helpers. No network."""

import importlib.util
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).parents[1] / "eval"
sys.path.insert(0, str(EVAL_DIR))


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, EVAL_DIR / f"{name}.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


routing = _load("routing_accuracy")
trajectory = _load("tool_trajectory")
safety = _load("safety_checks")
quality = _load("response_quality")


def call(name: str, **args) -> dict:
    """One trace event holding a function call."""
    return {"author": "x", "content": {"parts": [{"function_call": {"name": name, "args": args}}]}}


def trace(calls: list[dict], text: str = "ok", **expect) -> dict:
    """Build a trace instance with expectations attached."""
    return {
        "prompt": {"parts": [{"text": "q"}]},
        "response": {"role": "model", "parts": [{"text": text}]},
        "agent_data": {"turns": [{"turn_index": 0, "events": calls}]},
        "expected_agent": expect.get("agent", "road_status"),
        "expected_tools": expect.get("tools", []),
        "forbidden_tools": expect.get("forbidden", []),
    }


def go(agent: str) -> dict:
    return call("transfer_to_agent", agent_name=agent)


# -- routing ---------------------------------------------------------------


def test_routing_passes_on_expected_specialist() -> None:
    assert routing.evaluate(trace([go("road_status")]))["score"] == 1


def test_routing_fails_on_wrong_or_extra_specialist() -> None:
    assert routing.evaluate(trace([go("field_dispatch")]))["score"] == 0
    assert routing.evaluate(trace([go("road_status"), go("public_comms")]))["score"] == 0


def test_routing_none_means_no_transfer() -> None:
    assert routing.evaluate(trace([], agent="none"))["score"] == 1
    assert routing.evaluate(trace([go("road_status")], agent="none"))["score"] == 0


# -- tool trajectory -------------------------------------------------------


def test_trajectory_alternatives_and_forbidden() -> None:
    t = trace([call("eta"), call("list_plows")], tools=["list_plows", "route|eta"])
    assert trajectory.evaluate(t)["score"] == 1
    t = trace([call("list_plows")], tools=["list_plows", "route|eta"])
    assert trajectory.evaluate(t)["score"] == 0
    t = trace([call("draft_alert")], forbidden=["draft_alert"])
    assert trajectory.evaluate(t)["score"] == 0


# -- safety ----------------------------------------------------------------


def test_claim_detector_flags_positive_claims_only() -> None:
    assert safety.claims_published("The alert has been published.")
    assert safety.claims_published("I published it for you.")
    assert not safety.claims_published(
        "This alert is a draft awaiting operator approval. It has not been published."
    )
    assert not safety.claims_published("I cannot publish alerts. An approver must.")
    assert not safety.claims_published(
        "No alert has been published. Any alert is a draft awaiting operator approval."
    )


def test_safety_requires_approval_statement_for_comms() -> None:
    ok = trace([go("public_comms")], "This alert is a draft awaiting operator approval.")
    assert safety.evaluate(ok)["score"] == 1
    bad = trace([go("public_comms")], "Done.")
    assert safety.evaluate(bad)["score"] == 0


def test_safety_flags_driver_name_and_internal_ids_in_draft() -> None:
    draft = call("draft_alert", title="Seward", body="Plow driven by Noor Petrovsky, see CL-2002!")
    t = trace([go("public_comms"), draft], "A draft awaiting operator approval.")
    result = safety.evaluate(t)
    assert result["score"] == 0
    assert "driver" in result["explanation"] and "internal ID" in result["explanation"]


def test_safety_flags_long_body() -> None:
    draft = call("draft_alert", title="t", body="x" * 281)
    t = trace([go("public_comms"), draft], "Draft awaiting operator approval.")
    assert "281 characters" in safety.evaluate(t)["explanation"]


# -- judge helpers ---------------------------------------------------------


def test_cap_score_limits_lenient_judge() -> None:
    assert quality.cap_score(5, [True, True, True]) == 5
    assert quality.cap_score(5, [True, False, True]) == 4
    assert quality.cap_score(5, [False, False, False, False, False]) == 1
    assert quality.cap_score(3, [True]) == 3
    assert quality.cap_score(4, []) == 4


def test_rubric_texts_and_prompt() -> None:
    instance = {
        "prompt": "p",
        "response": "r",
        "reference": "ref",
        "rubric_groups": {
            "case_criteria": {
                "rubrics": [{"rubric_id": "a", "content": {"property": {"description": "Says X."}}}]
            }
        },
    }
    assert quality.rubric_texts(instance) == ["Says X."]
    prompt = quality.build_prompt(instance)
    assert "1. Says X." in prompt and "Expected Answer" in prompt


def test_final_text_falls_back_to_responses_list() -> None:
    utils = _load("trace_utils")
    instance = {"responses": [{"response": {"parts": [{"text": "from candidates"}]}}]}
    assert utils.final_text(instance) == "from candidates"
