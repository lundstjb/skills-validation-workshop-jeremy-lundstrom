# Managed Eval Service cross-check

This is a fictional, unofficial demonstration.

## Goal

Check whether the local judge scores agree with the managed ADK metrics. The config is `evals/eval_config_managed.yaml`. It maps `final_response_match` to `local_response_match`, `safety` to `local_safety` and `hallucination` to `local_grounding`.

## Result: could not be completed

The managed Eval Service returned `429 RESOURCE_EXHAUSTED` ("Judge model resource exhausted") on every attempt, so there are no managed scores to compare.

| Attempt | Input | Outcome |
|---|---|---|
| 1 | v3, gemini-2.5-flash, tuning set (30 cases), default region (global) | No results after about 9 minutes. The run was stopped. |
| 2 | Same traces, first 3 cases, default region | 429 on every retry. No results file. |
| 3 | Same 3 cases, `--region us-central1` | 429 on all 5 retries per metric. No results file. |

The same quota problem appeared earlier in the project when the managed service was first tried, which is why grading moved to the local judge. `agents-cli eval grade` offers `--project` and `--region` but no API key option, so the Gemini API route used for the local judge is not available for the managed metrics.

## What this means

The local judge remains the only grader for all twelve runs. Its scores are not validated against the managed metrics. To close this gap, rerun `agents-cli eval grade --traces <traces> --config evals/eval_config_managed.yaml --output <dir>` when the project quota allows, on one saved trace, and compare the three metric means with the local scores.
