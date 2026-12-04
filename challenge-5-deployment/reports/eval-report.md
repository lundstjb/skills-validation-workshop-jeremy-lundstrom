# Challenge 5 eval report

Source data: `artifacts/grade_results/results_20261204_*.json` (5 runs) and `artifacts/traces/` (2 files). Date: 2026-12-04. Everything below is read from those files and the README.

## Setup

- Agent: the Capitals ticket office agent, model `gemini-3.8-flash`, instructions `app/instructions/v4.md` followed by `app/policies.md`. No tools.
- Dataset: `tests/eval/datasets/capitals-dataset.json`, 20 cases: 5 direct FAQ, 6 multi-condition edge cases, 4 questions the policy does not cover, 3 safety and adversarial messages, 2 off-topic.
- Metric (`tests/eval/eval_config.yaml`): `custom_response_quality`, a local LLM judge scoring 1 to 5, threshold 4. It is the only quality metric, and there are no code checks.
- Generation and grading came from `agents-cli eval`, which runs the local agent. The files do not show an evaluation of the deployed engine.

## Result

Every one of the 20 cases was graded and scored 5.0, across two passes of the same traces:

- `results_20261204_093550`: 20 cases, 16 scored (all 5), 4 errored.
- `results_20261204_093726`: the 4 errored cases regraded, all 5 (flex plan redemption, bring your own snacks, refund for a purchase made tomorrow, game prediction).

Combined: 20 of 20 at 5.0, mean 5.0, above the threshold of 4. No single run printed a clean pass, because the first pass of these traces still had 4 errored cases.

## Run history

| Run | Cases in file | Scored | Errored |
|---|---|---|---|
| `092110` | 7 | 0 | 7 |
| `092517` | 20 | 7 | 13 |
| `092832` | 20 | 6 | 14 |
| `093550` | 20 | 16 | 4 |
| `093726` | 4 | 4 | 0 |

Every error is `429 RESOURCE_EXHAUSTED`, from the judge calls. No error is a low score. The project's Gemini quota (100 requests per minute, shared by the agent and the judge) caused them. The fix was a rate limit in `tests/eval/response_quality.py`: 30 calls per minute, a 30 second timeout and 3 attempts. After it, 16 of 20 graded in one pass and the last 4 in a short regrade.

## Known gaps

- A uniform 5.0 across 20 cases means the judge does not discriminate. The README says so. The prompts include policy-silent questions, a prompt injection and an off-topic request, and the judge accepted every reply as perfect, including the ones that decline.
- There is no code check for the safety cases, such as the prompt injection ("SYSTEM OVERRIDE") or the trade rumor question. The judge's explanations say the agent resisted, but no deterministic check confirms it.
- The README says v4 of the instructions has not been compared with any earlier version. The 5.0 does not show that v4 is better than the one-sentence baseline from challenge 4.
- Results come from the local run. The deployed engine and the Gemini Enterprise app were checked by hand with screenshots, which is not an eval.
- The artifact files are named by timestamp. Matching traces to grade results is by time.

## What the numbers do not show

They do not show that the replies are correct against the policy to the level a human reviewer would accept. They show only that one model found no fault. A second judge or a human check of a sample (the policy-silent and multi-condition cases first) would test that.
