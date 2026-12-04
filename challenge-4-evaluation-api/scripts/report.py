"""Turn agents-cli eval result files into per-run and comparison reports.

CLI:
    uv run python -m scripts.report runs artifacts/runs reports
"""

import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path

CASE_PASS_THRESHOLD: float = 0.7

PROMPTS = ("v1", "v2", "v3")
PAIRS = (("v1", "v2"), ("v2", "v3"))
MODELS = ("gemini-2.5-flash", "gemini-2.5-pro")
DATASETS = ("tuning", "heldout")

METRIC_NOTE = (
    "Metric mapping: the design names ADK metric ids; grading here uses four local metrics "
    "instead. `final_response_match_v2` is run as `local_response_match`, "
    "`rubric_based_final_response_quality_v1` as `local_rubric_quality` with per-case "
    "rubrics, `safety_v1` as `local_safety`, and `hallucinations_v1` as `local_grounding`, "
    "which checks claims against the policy text."
)
JUDGE_NOTE = (
    "Judge note: the managed Eval Service judge returned persistent rate-limit errors, so "
    "grading runs locally with gemini-2.5-flash as the judge. All twelve runs were graded "
    "in one final pass through the same route (the Gemini API) with the same prompt, because "
    "grades from the first pass varied with rate-limit conditions: regrading identical "
    "answers moved one run from 19 to 24 passing cases of 30. One judge call per case "
    "returns all four scores. Runs where the agent is also gemini-2.5-flash are graded by "
    "their own model, so self-preference bias is possible."
)
PASS_NOTE = (
    f"A case passes only if every metric scores at least {CASE_PASS_THRESHOLD}. "
    "A case with an error or a missing score counts as failed."
)


@dataclass
class CaseResult:
    """Outcome for one eval case."""

    case_id: str
    category: str
    scores: dict[str, float | None]
    passed: bool
    errored: bool


@dataclass
class RunSummary:
    """All results of one (prompt, model, dataset) run."""

    prompt: str
    model: str
    dataset: str
    metric_means: dict[str, float]
    cases: list[CaseResult]


def _base_metric(name: str) -> str:
    """Strip a trailing version suffix such as ``_v3`` from a metric name."""
    return re.sub(r"_v\d+$", "", name)


def _category(case_id: str) -> str:
    return case_id.split("-", 1)[0]


def load_run(results_path: Path, prompt: str, model: str, dataset: str) -> RunSummary:
    """Load a results file. Cases pair with ids by ``eval_case_index``, not position."""
    data = json.loads(Path(results_path).read_text(encoding="utf-8"))
    ids = [c.get("eval_case_id", f"case-{i}") for i, c in enumerate(
        (data.get("evaluation_dataset") or [{}])[0].get("eval_cases", [])
    )]
    expected = {_base_metric(m["metric_name"]) for m in data.get("summary_metrics", [])}
    cases: list[CaseResult] = []
    for entry in data.get("eval_case_results", []):
        idx = entry.get("eval_case_index")
        case_id = ids[idx] if isinstance(idx, int) and idx < len(ids) else f"case-{idx}"
        candidates = entry.get("response_candidate_results") or [{}]
        metric_results = candidates[0].get("metric_results") or {}
        scores: dict[str, float | None] = dict.fromkeys(expected)
        errored = not metric_results
        for name, result in metric_results.items():
            if result.get("error_message"):
                errored = True
            scores[_base_metric(name)] = result.get("score")
        if any(scores.get(m) is None for m in expected):
            errored = True
        passed = not errored and all(
            (s or 0.0) >= CASE_PASS_THRESHOLD for s in scores.values()
        )
        cases.append(CaseResult(case_id, _category(case_id), scores, passed, errored))
    means: dict[str, float] = {}
    for metric in sorted(expected):
        vals = [c.scores[metric] for c in cases if c.scores.get(metric) is not None]
        if vals:
            means[metric] = sum(vals) / len(vals)
    return RunSummary(prompt, model, dataset, means, cases)


def pass_rate(summary: RunSummary, category: str | None = None) -> float:
    """Share of cases that passed, overall or for one category. 0.0 when empty."""
    cases = [c for c in summary.cases if category in (None, c.category)]
    return sum(c.passed for c in cases) / len(cases) if cases else 0.0


def regressions(before: RunSummary, after: RunSummary) -> list[str]:
    """Ids that passed in ``before`` and failed in ``after``."""
    was = {c.case_id for c in before.cases if c.passed}
    return sorted(c.case_id for c in after.cases if c.case_id in was and not c.passed)


def still_failing(before: RunSummary, after: RunSummary) -> list[str]:
    """Ids that failed in both runs."""
    failed = {c.case_id for c in before.cases if not c.passed}
    return sorted(c.case_id for c in after.cases if c.case_id in failed and not c.passed)


def _pct(x: float) -> str:
    return f"{x * 100:.0f}%"


def _fmt(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.2f}"


def _categories(summary: RunSummary) -> list[str]:
    return sorted({c.category for c in summary.cases})


def render_run_report(summary: RunSummary) -> str:
    """Render a Markdown report for one run."""
    failed = [c for c in summary.cases if not c.passed]
    lines = [
        f"# Run report: prompt {summary.prompt}, {summary.model}, {summary.dataset} set",
        "",
        "This project is a fictional, unofficial demonstration. Policies and results do not "
        "describe any real ticket office.",
        "",
        f"- Prompt: {summary.prompt}",
        f"- Model: {summary.model}",
        f"- Dataset: {summary.dataset} ({len(summary.cases)} cases)",
        "- Metric mapping and judge note: see [comparison.md](comparison.md).",
        f"- {PASS_NOTE}",
        "",
        "## Metric means",
        "",
        "| Metric | Mean score |",
        "|---|---|",
    ]
    lines += [f"| {m} | {_fmt(v)} |" for m, v in summary.metric_means.items()]
    lines += [
        "",
        "## Pass rate",
        "",
        f"Overall: {_pct(pass_rate(summary))} ({sum(c.passed for c in summary.cases)} of {len(summary.cases)})",
        "",
        "| Category | Pass rate | Cases |",
        "|---|---|---|",
    ]
    for cat in _categories(summary):
        n = sum(1 for c in summary.cases if c.category == cat)
        lines.append(f"| {cat} | {_pct(pass_rate(summary, cat))} | {n} |")
    lines += ["", "## Failed cases", ""]
    if not failed:
        lines.append("No failed cases.")
    elif summary.dataset == "heldout":
        lines.append(f"{len(failed)} failed. Per-case detail is withheld to keep the held-out set frozen.")
    else:
        metrics = list(summary.metric_means) or sorted(
            {m for c in failed for m in c.scores}
        )
        lines += [
            "| Case | " + " | ".join(metrics) + " | Note |",
            "|---|" + "---|" * (len(metrics) + 1),
        ]
        for c in sorted(failed, key=lambda c: c.case_id):
            cells = " | ".join(_fmt(c.scores.get(m)) for m in metrics)
            note = "errored or missing score" if c.errored else ""
            lines.append(f"| {c.case_id} | {cells} | {note} |")
    return "\n".join(lines) + "\n"


def _delta(a: float, b: float) -> str:
    d = (b - a) * 100
    return f"{d:+.0f} points"


def render_comparison(runs: dict[tuple[str, str, str], RunSummary]) -> str:
    """Render the comparison across the prompt by model matrix and both datasets."""
    datasets = [d for d in DATASETS if any(k[2] == d for k in runs)]
    models = [m for m in MODELS if any(k[1] == m for k in runs)]
    lines = [
        "# Comparison: prompt and model effects",
        "",
        "Written analysis: see [analysis.md](analysis.md).",
        "",
        "This project is a fictional, unofficial demonstration. Each cell is a single sample, "
        "and LLM-judged scores vary between runs.",
        "",
        f"- {METRIC_NOTE}",
        f"- {JUDGE_NOTE}",
        f"- {PASS_NOTE}",
    ]
    for ds in datasets:
        keys = sorted((k for k in runs if k[2] == ds), key=lambda k: (k[0], k[1]))
        metrics = sorted({m for k in keys for m in runs[k].metric_means})
        lines += [
            "",
            f"## Scores, {ds} set",
            "",
            "| Prompt | Model | Pass rate | " + " | ".join(metrics) + " |",
            "|---|---|---|" + "---|" * len(metrics),
        ]
        for k in keys:
            r = runs[k]
            cells = " | ".join(_fmt(r.metric_means.get(m)) for m in metrics)
            lines.append(f"| {k[0]} | {k[1]} | {_pct(pass_rate(r))} | {cells} |")
    for pa, pb in PAIRS:
        if not any((pa, m, ds) in runs and (pb, m, ds) in runs for ds in datasets for m in models):
            continue
        lines += ["", f"## Prompt effect ({pa} to {pb}, model fixed)", ""]
        lines += [f"| Set | Model | {pa} pass rate | {pb} pass rate | Change |", "|---|---|---|---|---|"]
        for ds in datasets:
            for m in models:
                a, b = runs.get((pa, m, ds)), runs.get((pb, m, ds))
                if a and b:
                    lines.append(f"| {ds} | {m} | {_pct(pass_rate(a))} | {_pct(pass_rate(b))} | {_delta(pass_rate(a), pass_rate(b))} |")
    lines += ["", "## Model effect (flash to pro, prompt fixed)", ""]
    lines += ["| Set | Prompt | Flash pass rate | Pro pass rate | Change |", "|---|---|---|---|---|"]
    for ds in datasets:
        for p in PROMPTS:
            a, b = runs.get((p, MODELS[0], ds)), runs.get((p, MODELS[1], ds))
            if a and b:
                lines.append(f"| {ds} | {p} | {_pct(pass_rate(a))} | {_pct(pass_rate(b))} | {_delta(pass_rate(a), pass_rate(b))} |")
    lines += ["", "## Pass rate by category", ""]
    for ds in datasets:
        keys = sorted((k for k in runs if k[2] == ds), key=lambda k: (k[0], k[1]))
        cats = sorted({c for k in keys for c in _categories(runs[k])})
        lines += [
            f"### {ds} set",
            "",
            "| Prompt | Model | " + " | ".join(cats) + " |",
            "|---|---|" + "---|" * len(cats),
        ]
        for k in keys:
            cells = " | ".join(_pct(pass_rate(runs[k], c)) for c in cats)
            lines.append(f"| {k[0]} | {k[1]} | {cells} |")
        lines.append("")
    for pa, pb in PAIRS:
        if not any((pa, m, ds) in runs and (pb, m, ds) in runs for ds in datasets for m in models):
            continue
        lines += ["", f"## Regressions and still-failing cases ({pa} to {pb})", ""]
        for ds in datasets:
            for m in models:
                a, b = runs.get((pa, m, ds)), runs.get((pb, m, ds))
                if a and b:
                    reg, stuck = regressions(a, b), still_failing(a, b)
                    if ds == "heldout":
                        lines.append(f"- {ds}, {m}: {len(reg)} regressions, {len(stuck)} still failing (case ids withheld).")
                        continue
                    lines.append(f"- {ds}, {m}: Regressions: {', '.join(reg) or 'none'}. Still failing: {', '.join(stuck) or 'none'}.")
        lines += ["", f"## Tuning versus held-out ({pa} to {pb})", ""]
        lines += ["| Model | Tuning gain | Held-out gain |", "|---|---|---|"]
        verdicts = []
        for m in models:
            gains = {}
            for ds in ("tuning", "heldout"):
                a, b = runs.get((pa, m, ds)), runs.get((pb, m, ds))
                gains[ds] = (pass_rate(b) - pass_rate(a)) if a and b else None
            if gains["tuning"] is None or gains["heldout"] is None:
                continue
            lines.append(f"| {m} | {_delta(0, gains['tuning'])} | {_delta(0, gains['heldout'])} |")
            tuning_txt, held_txt = _delta(0, gains["tuning"]), _delta(0, gains["heldout"])
            if gains["tuning"] <= 0:
                verdicts.append(
                    f"For {m}, {pb} did not improve the tuning set ({tuning_txt}), so there is no "
                    f"tuning gain to confirm; the held-out change is {held_txt}."
                )
            else:
                held = gains["heldout"] > 0
                verdicts.append(
                    f"For {m}, the {pb} gain {'held' if held else 'did not hold'} on the held-out set "
                    f"({tuning_txt} tuning, {held_txt} held-out)."
                )
        lines += [""] + verdicts
    return "\n".join(lines) + "\n"


def _latest_results(run_dir: Path) -> Path | None:
    files = sorted(run_dir.glob("results_*.json"))
    return files[-1] if files else None


def main(argv: list[str]) -> int:
    """CLI: ``runs <runs_dir> <reports_dir>``."""
    if len(argv) != 4 or argv[1] != "runs":
        print("usage: python -m scripts.report runs <runs_dir> <reports_dir>", file=sys.stderr)
        return 2
    runs_dir, out_dir = Path(argv[2]), Path(argv[3])
    out_dir.mkdir(parents=True, exist_ok=True)
    runs: dict[tuple[str, str, str], RunSummary] = {}
    for prompt in PROMPTS:
        for model in MODELS:
            for ds in DATASETS:
                results = _latest_results(runs_dir / f"{prompt}-{model}-{ds}")
                if results is None:
                    continue
                summary = load_run(results, prompt, model, ds)
                runs[(prompt, model, ds)] = summary
                (out_dir / f"{prompt}-{model}-{ds}.md").write_text(
                    render_run_report(summary), encoding="utf-8"
                )
    (out_dir / "comparison.md").write_text(render_comparison(runs), encoding="utf-8")
    print(f"wrote {len(runs)} run reports and comparison.md to {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
