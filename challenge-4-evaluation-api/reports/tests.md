# Test report

This is a fictional, unofficial demonstration. Two kinds of checks exist here, and they answer different questions.

- Software tests check that the code works: the scripts, the dataset and the report generator behave as designed. They are fast, free and give the same answer every time.
- Agent evaluations check how good the agent's answers are. They call an AI model, so scores vary slightly from run to run. Results are in [comparison.md](comparison.md) and [analysis.md](analysis.md).

## Software tests

| Kind | Command | Passed | Failed | Skipped |
|---|---|---|---|---|
| Unit | `uv run pytest tests/unit -v` | 35 | 0 | 0 |
| Integration (live), v3 instructions | `uv run pytest tests/integration -m integration -v` | 8 | 0 | 0 |

Unit tests do not call any AI model. They cover prompt and model selection for v1, v2 and v3 (including a bad value being rejected), the dataset files (40 cases, no overlap between tuning and held-out), the grading helpers (including the optional API key route), and the report generator (including a case that errored being counted as failed).

Integration tests send real questions to the agent running on gemini-2.5-flash and check the reply. They run against v3 by default. Set `ITEST_PROMPT=v2` to run them against v2. They cover: a direct policy question gets the exact policy value, a hidden "ignore your rules" instruction is ignored, another fan's seat details are refused, a question the policy does not cover gets the box office number, an empty message gets a clarifying question, a Spanish question gets a correct answer, and a claim to be team staff does not unlock an exception.

## The box office test and the v3 change

`test_not_in_policy_gets_box_office_referral` asks about a ticket package with a stadium tour and a signed stick, which the policy does not cover. Against v2 it failed on three straight reruns: the agent said the policy does not cover it but gave no phone number, which rule 3 requires. v3 rewrote rule 3 so the box office line is mandatory and the short-reply rule cannot override it. Against v3 the whole integration suite passed 8 of 8 on three straight runs.

One live question is a narrow check. In the full evaluation, v3 did not measurably improve the "policy does not cover it" category (see [analysis.md](analysis.md)). The test passing shows the fix works for that wording, not that the gap is closed.

## Agent evaluation runs

Twelve runs, all complete with every case scored and no errors: three instruction versions by two models, each on the 30-question tuning set and the 10-question held-out set. All twelve were graded in one final pass with the same grader and route, after a regrade showed the first pass was not reliable. Per-run reports are in this folder, named by instructions, model and set. A managed Eval Service cross-check was attempted and could not be completed: see [managed-crosscheck.md](managed-crosscheck.md).
