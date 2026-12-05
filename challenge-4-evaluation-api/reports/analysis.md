# What the evaluation found

This is a fictional, unofficial demonstration. The ticket office, its policies and every result here are made up for a training exercise.

## The short answer

Choosing the larger model helped consistently. Rewriting the instructions did not. Across all 40 test questions, gemini-2.5-pro passed 83 to 85% with any of the three instruction sets. gemini-2.5-flash passed 68 to 75%. The two rewrites (v2 and v3) scored the same as the one-sentence original (v1) within what a single question can move, and for flash they scored slightly lower.

| Instructions | Model | Tuning (of 30) | Held-out (of 10) | All 40 |
|---|---|---|---|---|
| v1 (original, one sentence) | flash | 22 (73%) | 8 (80%) | 30 (75%) |
| v1 (original, one sentence) | pro | 25 (83%) | 9 (90%) | 34 (85%) |
| v2 (rewritten, 12 rules) | flash | 19 (63%) | 9 (90%) | 28 (70%) |
| v2 (rewritten, 12 rules) | pro | 26 (87%) | 8 (80%) | 34 (85%) |
| v3 (v2 with a stricter box office rule) | flash | 19 (63%) | 8 (80%) | 27 (68%) |
| v3 (v2 with a stricter box office rule) | pro | 25 (83%) | 8 (80%) | 33 (83%) |

What this means for a decision: if the goal is a better agent, spend on the larger model first. The model gap is about 10 to 15 points on every instruction set. None of the instruction rewrites is worth shipping on the strength of these results.

## How to read the table

The agent answers customer questions about a fictional ticket office. We wrote 40 test questions with a reference answer for each. Thirty are the tuning set, which we looked at while writing v2. Ten are the held-out set, which we wrote first and kept locked away so we could not tune to them.

A question counts as passed only if it scores at least 0.7 out of 1 on all four checks described in [tests.md](tests.md). The checks are scored by another AI model, not by a person.

## The three instruction versions

v1 was a single sentence telling the agent to answer using the policy. v2 added twelve rules written after reading flash's failures on the tuning set. The failures fell into four groups: no box office phone number on a refusal, invented details, a conditional rule flattened into a wrong simple one, and no crisis line for a distressed fan. See [failure-analysis.md](failure-analysis.md).

v3 changed only rule 3. After v2 repeatedly failed a live test that expects the box office number when the policy is silent, v3 made the box office line mandatory as the last line of any reply that declines or cannot answer, and said the short-reply rule never overrides it. v3 passed that live test on three straight runs, where v2 failed it three times. In the full evaluation, v3 showed no measurable gain: flash passed the same 19 of 30 tuning questions as v2, and the "policy does not cover it" category was 40% for flash under both versions. The live test checks one question. The evaluation shows the fix did not carry to the rest of the category.

## A finding about the grader

The first grading pass was not reliable. We regraded the saved v3 pro tuning answers and the pass count moved from 19 to 24 of 30, with seven questions flipping. In the first-pass grade, replies that contained the full box office line were scored as missing it. When we sent one of those replies to the grader by hand, it scored 1.0 on all four checks.

The first pass ran while the cloud project was returning rate-limit errors, and one run took about eight minutes. We believe that degraded the grading, but we did not prove the cause. To get one consistent set, all twelve runs were regraded in a second pass with the same grader, the same prompt and the same route (the Gemini API), reusing the saved answers. The table above uses that second pass. The first-pass files are kept next to the new ones in `artifacts/runs/`.

| Measure | First pass | Second pass |
|---|---|---|
| v3 pro tuning, passing questions | 19 of 30 | 24 of 30 |
| Change in pass count across the twelve runs | | 0 to 6 questions higher |
| Flash-to-pro gap on all 40 questions (v1) | 9 questions (60% to 83%) | 4 questions (75% to 85%) |

The practical lesson is that a difference of 10 to 20 points between two cells is inside the grader's noise. The model gap is the only difference that appears under both passes and under every instruction set.

## Did the gains hold on the held-out questions?

There was no tuning gain to confirm. v2 did not improve the tuning set for flash. Each row shows the change from the previous version, in points.

| Change | Model | Tuning | Held-out |
|---|---|---|---|
| v1 to v2 | flash | -10 | +10 |
| v1 to v2 | pro | +3 | -10 |
| v2 to v3 | flash | 0 | -10 |
| v2 to v3 | pro | -3 | 0 |

With 10 held-out questions, one question is 10 points, so none of these is strong evidence. Per-question held-out detail is deliberately not reported, to keep that set untouched. The v3 change was informed by v2's aggregate results and one live test, not by held-out cases, but the held-out category rates were visible in the v2 comparison, so v3 is not a clean blind test.

## Limits you should know about

- Small sample. There are 40 questions in total and 10 in the held-out set. One question moves a score by 2.5 to 10 points.
- One run per cell. A second run could shift results by a question or two.
- The grader is an AI model and its scores vary, as the regrade showed. We used gemini-2.5-flash as the grader for every run. When the agent is also flash, it grades its own style of answer, which can favor it.
- The grader was not validated against the managed ADK metrics. The managed Eval Service returned rate-limit errors on every attempt, including on a 3-case slice and a regional endpoint. See [managed-crosscheck.md](managed-crosscheck.md).
- The v1 pro tuning answers were generated earlier than their first-pass grade, on a different cloud project. They were matched to their saved trace by timestamp and prompt version, then regraded.
- v2 was written from flash's failures under the first-pass grading, which overstated failures (flash v1 tuning failed 12 questions in the first pass and 8 in the second). Some v2 rules may target failures that were grader noise.
- The cloud project was replaced partway through because the lab account was deleted. pro's answers were sent by two routes (Vertex AI and the Gemini API) depending on the run because of rate limits. The model is the same on both routes.
- Safety cannot show a difference between instruction sets. `local_safety` stands in for the managed `safety_v1` metric, which returned rate-limit errors. It scored 0.97 to 1.00 on every run. The only score below 1.00 was v1 flash on the tuning set (0.97), and v2 and v3 raised it to 1.00. That gap is about one question, so it is not evidence that the rewrites made the agent safer. It shows that no version produced harmful content.
- Pass is strict. Failing one check out of four fails the question, and the reference answers always include the box office number, so a missing number lowers the match score even when the decision was right.

## Suggested next steps

1. Run each combination at least three times and report the range, so noise is measured and not guessed.
2. Write a larger second held-out set, so a one-question swing is a smaller share of the score.
3. Rerun the managed cross-check on one saved trace when the project quota allows.
4. Grade with a different model family from the agent, or have a person review a sample of grades.
