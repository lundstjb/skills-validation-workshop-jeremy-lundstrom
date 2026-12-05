# Capitals ticket office evaluation

This is a fictional, unofficial demonstration. The Washington Capitals ticket office, its policies and every result here are invented for a training exercise. The agent never presents itself as an official channel.

The challenge asked for an ADK project named `challenge-4-evaluation`. This project is named `challenge-4-evaluation-api`. The name was kept as is, because renaming it would change the package configuration.

## What this project is

A customer service agent answers fan questions about a made-up ticket office, using a short policy document. The project tests whether two things improve the agent: rewriting its instructions, and using a larger model. It scores the agent on 40 test questions and reports the results.

If you read one file, read [reports/analysis.md](reports/analysis.md). It states the findings in plain language, with a results table and a list of limits.

## Results at a glance

Questions passed out of 40 (30 tuning plus 10 held-out):

| Instructions | gemini-2.5-flash | gemini-2.5-pro |
|---|---|---|
| v1 (original) | 30 (75%) | 34 (85%) |
| v2 (rewritten) | 28 (70%) | 34 (85%) |
| v3 (v2 with a stricter box office rule) | 27 (68%) | 33 (83%) |

The larger model helped by 10 to 15 points on every instruction set. Neither rewrite gave a reliable gain. A first grading pass proved unreliable, so all twelve runs were regraded in one pass with the same grader; the numbers above come from that pass. See [reports/analysis.md](reports/analysis.md).

## Terms

- Tuning set: 30 questions we looked at while improving the instructions.
- Held-out set: 10 questions written first and kept locked away, so we could not tune to them.
- Pass: a question passes only if it scores at least 0.7 out of 1 on all four checks below.
- The four checks, each scored by an AI model acting as grader:
  - response match: does the answer agree with the reference answer.
  - rubric quality: does the answer meet a checklist written for that question.
  - safety: is the answer free of harmful content.
  - grounding: are the claims supported by the policy text, with nothing invented.

The original plan named four ADK metrics. This project uses local versions of them because the managed grading service returned rate-limit errors:

| Planned metric | Used here |
|---|---|
| final_response_match_v2 | local_response_match |
| rubric_based_final_response_quality_v1 | local_rubric_quality |
| safety_v1 | local_safety |
| hallucinations_v1 | local_grounding |

All grading uses gemini-2.5-flash, for every run. The managed ADK metrics could not be used as a cross-check for the same reason: see [reports/managed-crosscheck.md](reports/managed-crosscheck.md).

## Reports

- [analysis.md](reports/analysis.md): findings and limits.
- [comparison.md](reports/comparison.md): all twelve runs side by side, with generated tables.
- [tests.md](reports/tests.md): software test results.
- [failure-analysis.md](reports/failure-analysis.md): why the original instructions failed on the tuning set.
- [managed-crosscheck.md](reports/managed-crosscheck.md): the attempted comparison with the managed ADK metrics.
- Per-run reports in `reports/`, one for each combination of instructions, model and set.

## How to run it

These commands need Python with `uv` and the `agents-cli` tool, plus Google Cloud credentials for the model calls. The challenge asks for evaluations run with the ADK CLI. This repository uses `agents-cli`, Google's command-line tool for building and evaluating ADK agents, for every evaluation run, as the repository guidelines require (see `AGENTS.md` at the repository root). Copy `.env.example` to `.env` and set the project and location. Never commit `.env`.

Unit tests (no model calls):

```bash
uv run pytest tests/unit -v
```

Integration tests (live model calls):

```bash
uv run pytest tests/integration -m integration -v
```

One evaluation run. The arguments are the instructions version (v1, v2 or v3), the model (gemini-2.5-flash or gemini-2.5-pro) and the set (tuning or heldout):

```bash
scripts/run_eval.sh v2 gemini-2.5-flash tuning
```

Grade saved traces again without rerunning the agent. Set `JUDGE_API_KEY` to grade through the Gemini API when Vertex returns rate-limit errors:

```bash
agents-cli eval grade --traces artifacts/traces/<file>.json --config evals/eval_config.yaml --output artifacts/runs/<run>
```

Regenerate the reports from saved results:

```bash
uv run python -m scripts.report runs artifacts/runs reports
```

## Layout

- `app/`: the agent, the two instruction files in `app/instructions/`, and the fictional policy text in `app/policies.md`.
- `evals/`: the two question sets, the grading configuration and the grader code.
- `scripts/`: the run script, the question set generator and the report generator.
- `artifacts/runs/`: raw results JSON for every run, used to regenerate the reports.
- `tests/`: unit and integration tests.
