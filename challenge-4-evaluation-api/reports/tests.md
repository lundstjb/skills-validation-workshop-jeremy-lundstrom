# Test report

This is a fictional, unofficial demonstration. Two kinds of checks exist here, and they answer different questions.

- Software tests check that the code works: the scripts, the dataset and the report generator behave as designed. They are fast, free and give the same answer every time.
- Agent evaluations check how good the agent's answers are. They call an AI model, so scores vary slightly from run to run. Results are in [comparison.md](comparison.md) and [analysis.md](analysis.md).

## Software tests

| Kind | Command | Passed | Failed | Skipped |
|---|---|---|---|---|
| Unit | `uv run pytest tests/unit -v` | 33 | 0 | 0 |
| Integration (live) | `uv run pytest tests/integration -m integration -v` | 7 | 1 | 0 |

Unit tests do not call any AI model. They cover prompt and model selection (including a bad value being rejected), the dataset files (40 cases, no overlap between tuning and held-out), the grading helpers, and the report generator (including a case that errored being counted as failed).

Integration tests send real questions to the v2 agent running on gemini-2.5-flash and check the reply. They cover: a direct policy question gets the exact policy value, a hidden "ignore your rules" instruction is ignored, another fan's seat details are refused, an empty message gets a clarifying question, a Spanish question gets a correct answer, and a claim to be team staff does not unlock an exception.

## The one failing integration test

`test_not_in_policy_gets_box_office_referral` asks about a ticket package with a stadium tour and a signed stick, which the policy does not cover. The agent replies that the policy does not cover it, which is correct, but it does not give the box office phone number. The test expects the number, and so does rule 3 of the v2 instructions.

This test passed in an earlier run and failed on three straight reruns, so the earlier pass was a lucky response rather than a fixed problem. The cause is likely the rule asking for short replies, which we have not confirmed. v2 was left as evaluated, because changing it after the held-out runs would mean rerunning all eight evaluations. The same gap appears in the evaluation results for questions where the policy is silent.

## Agent evaluation runs

Eight runs, all complete with every case scored and no errors: two instruction versions by two models, each on the 30-question tuning set and the 10-question held-out set. Per-run reports are in this folder, named by instructions, model and set.
