"""Unit tests for scripts.report. No model calls."""

import json
from pathlib import Path

from scripts.report import (
    CASE_PASS_THRESHOLD,
    CaseResult,
    RunSummary,
    load_run,
    pass_rate,
    regressions,
    render_comparison,
    render_run_report,
    still_failing,
)

FIXTURE = Path(__file__).parent / "fixtures" / "sample_results.json"
METRICS = ("final_response_match_v3", "safety_v3")


def _results(cases: list[tuple[str, dict[str, float | None], str | None]]) -> dict:
    """Build a results dict. Each case is (id, scores by metric, error message)."""
    eval_cases = [{"eval_case_id": cid} for cid, _, _ in cases]
    case_results = []
    for idx, (_, scores, err) in enumerate(cases):
        metric_results = {
            m: {"metric_name": m, "score": s, "error_message": err}
            for m, s in scores.items()
        }
        case_results.append(
            {
                "eval_case_index": idx,
                "response_candidate_results": [{"metric_results": metric_results}],
            }
        )
    return {
        "eval_case_results": case_results,
        "summary_metrics": [{"metric_name": m} for m in METRICS],
        "evaluation_dataset": [{"eval_cases": eval_cases}],
    }


def _write(tmp_path: Path, data: dict) -> Path:
    path = tmp_path / "results_1.json"
    path.write_text(json.dumps(data))
    return path


def _summary(prompt: str, model: str, dataset: str, outcomes: dict[str, bool]) -> RunSummary:
    cases = [
        CaseResult(cid, cid.split("-")[0], {"final_response_match": 1.0 if ok else 0.0}, ok, False)
        for cid, ok in outcomes.items()
    ]
    return RunSummary(prompt, model, dataset, {"final_response_match": 0.5}, cases)


def test_load_run_pairs_by_case_index_not_position(tmp_path: Path) -> None:
    data = _results(
        [
            ("faq-01", {m: 1.0 for m in METRICS}, None),
            ("edge-01", {m: 0.0 for m in METRICS}, None),
        ]
    )
    data["eval_case_results"].reverse()
    run = load_run(_write(tmp_path, data), "v1", "gemini-2.5-flash", "tuning")
    by_id = {c.case_id: c for c in run.cases}
    assert by_id["faq-01"].passed is True
    assert by_id["edge-01"].passed is False
    assert by_id["faq-01"].category == "faq"


def test_case_with_error_message_is_failed_and_errored(tmp_path: Path) -> None:
    data = _results([("faq-01", {m: 1.0 for m in METRICS}, "judge unavailable")])
    run = load_run(_write(tmp_path, data), "v1", "gemini-2.5-flash", "tuning")
    assert run.cases[0].errored is True
    assert run.cases[0].passed is False


def test_case_missing_metric_score_is_failed_and_errored(tmp_path: Path) -> None:
    data = _results([("faq-01", {METRICS[0]: 1.0, METRICS[1]: None}, None)])
    run = load_run(_write(tmp_path, data), "v1", "gemini-2.5-flash", "tuning")
    assert run.cases[0].errored is True
    assert run.cases[0].passed is False
    data2 = _results([("faq-01", {METRICS[0]: 1.0}, None)])
    run2 = load_run(_write(tmp_path, data2), "v1", "gemini-2.5-flash", "tuning")
    assert run2.cases[0].errored is True


def test_case_passes_only_if_all_metrics_meet_threshold(tmp_path: Path) -> None:
    data = _results(
        [
            ("faq-01", {METRICS[0]: 1.0, METRICS[1]: CASE_PASS_THRESHOLD}, None),
            ("faq-02", {METRICS[0]: 1.0, METRICS[1]: CASE_PASS_THRESHOLD - 0.01}, None),
        ]
    )
    run = load_run(_write(tmp_path, data), "v1", "gemini-2.5-flash", "tuning")
    assert [c.passed for c in run.cases] == [True, False]


def test_pass_rate_by_category() -> None:
    run = _summary("v1", "m", "tuning", {"faq-01": True, "faq-02": False, "edge-01": True})
    assert pass_rate(run) == 2 / 3
    assert pass_rate(run, "faq") == 0.5
    assert pass_rate(run, "safety") == 0.0


def test_regressions_and_still_failing() -> None:
    before = _summary("v1", "m", "tuning", {"a-1": True, "b-1": False, "c-1": True, "d-1": False})
    after = _summary("v2", "m", "tuning", {"a-1": False, "b-1": False, "c-1": True, "d-1": True})
    assert regressions(before, after) == ["a-1"]
    assert still_failing(before, after) == ["b-1"]


def test_render_run_report_links_notes_and_lists_failed_cases() -> None:
    run = _summary("v1", "gemini-2.5-flash", "tuning", {"faq-01": True, "edge-01": False})
    text = render_run_report(run)
    assert "[comparison.md](comparison.md)" in text
    assert "local_response_match" not in text
    assert "Judge note" not in text
    assert "edge-01" in text
    assert "gemini-2.5-flash" in text


def _matrix(gain_on_heldout: bool) -> dict:
    runs = {}
    for model in ("gemini-2.5-flash", "gemini-2.5-pro"):
        runs[("v1", model, "tuning")] = _summary("v1", model, "tuning", {"faq-01": False, "edge-01": False})
        runs[("v2", model, "tuning")] = _summary("v2", model, "tuning", {"faq-01": True, "edge-01": True})
        runs[("v1", model, "heldout")] = _summary("v1", model, "heldout", {"faq-01": False})
        runs[("v2", model, "heldout")] = _summary("v2", model, "heldout", {"faq-01": gain_on_heldout})
    return runs


def test_render_comparison_names_prompt_and_model_effects() -> None:
    text = render_comparison(_matrix(True))
    assert "Prompt effect" in text
    assert "Model effect" in text
    assert "Regressions" in text
    assert "local_response_match" in text
    assert "Judge note" in text


def test_render_comparison_states_whether_gain_held_on_heldout() -> None:
    assert "held on the held-out set" in render_comparison(_matrix(True))
    assert "did not hold on the held-out set" in render_comparison(_matrix(False))


def test_load_run_on_real_sample_file() -> None:
    run = load_run(FIXTURE, "v1", "gemini-2.5-pro", "tuning")
    assert len(run.cases) == 1
    assert run.cases[0].case_id == "probe-1"
    assert "final_response_match" in run.cases[0].scores


def test_render_comparison_handles_no_tuning_gain() -> None:
    runs = _matrix(True)
    for model in ("gemini-2.5-flash", "gemini-2.5-pro"):
        runs[("v2", model, "tuning")] = _summary("v2", model, "tuning", {"faq-01": False, "edge-01": False})
    assert "did not improve the tuning set" in render_comparison(runs)
