# Challenge 2 eval report

Source data: `artifacts/grade_results/results_20261203_*.json` (4 runs) and `artifacts/traces/traces_20261203_*.json` (4 files). Date: 2026-12-03. Everything below is read from those files.

## Setup

- Agent: the Old City Stays concierge. It answers from a private document search first, falls back to Google Search, and cites a `Sources:` line.
- Dataset: `tests/eval/datasets/basic-dataset.json`, 8 cases: private checkout and late fee, private pet fee and limit, live weather only, mixed dog and game day, fallback to search for a public question, no invented policy (crib), off-topic declined, booking request declined.
- Metrics (`tests/eval/eval_config.yaml`):

| Metric | Type | Threshold |
|---|---|---|
| `behavior_checks` | code: expected and forbidden tools, first tool, required and forbidden text, a `Sources:` line | 1.0 |
| `custom_response_quality` | local LLM judge, 1 to 5 | 4 |

## Result

Final full run, `results_20261203_131621` (8 cases): `behavior_checks` 1.0, judge mean 5.0, no errored cases. Both clear their thresholds.

## Run history

| Run | Cases | behavior_checks | Judge mean |
|---|---|---|---|
| `124705` | 8 | 0.97 (7 of 8 cases at 1.0) | 5.0 |
| `124836` | 8 | 1.0 | 5.0 |
| `131108` | 5 (checkout, pet fee, weather, off-topic, booking) | 1.0 | 5.0 |
| `131621` | 8 | 1.0 | 5.0 |

The one failure was in run `124705`, case `private_checkout_and_late_fee`: 4 of 5 checks passed, with the message "failed: answer contains '11 AM'". The reply read "Standard check-out is at 11:00 AM", which is correct. The current dataset accepts either "11 AM" or "11:00 AM", and the next run, with the same reply wording, passed. So the failure came from a check that was too strict, not from the agent. The files do not record when the check was loosened. The dataset and check files were committed once, in their final form, so there is no diff to point to.

The two later runs (`131108` and `131621`) were reruns. The files do not say why they were made.

## What the checks cover

- Routing: private questions call the private search agent and not Google; live questions call the Google search agent.
- Fallback: a public question not in the private documents falls back to search and says the host documents did not cover it.
- Grounding: the crib question returns no invented policy and ends with `Sources: none`.
- Refusals: off-topic and booking requests are declined in one sentence, and the booking reply points the user to the host.

## Known gaps

- The judge gave 5.0 to all 8 cases in every run. A uniform top score points to a lenient judge, so the judge mean says little about quality. The code metric carries the real signal.
- 8 cases written by the same author as the agent. There are no adversarial or injection cases and no multi-turn cases.
- Live search answers (weather, day trip) change over time, so only their structure is checkable.
- Run 3 graded 5 of the 8 cases, so it is not a full run.

## What the numbers do not show

They do not show that the private documents are complete, or that the retrieval returns the right passage for questions outside these 8. They also do not show behavior under tool failure.
