# What the evaluation found

This is a fictional, unofficial demonstration. The ticket office, its policies and every result here are made up for a training exercise.

## The short answer

Choosing the larger model mattered far more than rewriting the instructions. Across all 40 test questions, the larger model (gemini-2.5-pro) answered about 80% correctly with either set of instructions. The smaller model (gemini-2.5-flash) answered about 60% correctly with either set. The rewritten instructions (v2) did not produce a reliable gain for either model.

| Instructions | Model | Tuning questions passed (of 30) | Held-out questions passed (of 10) | All 40 |
|---|---|---|---|---|
| v1 (original, one sentence) | flash | 18 (60%) | 6 (60%) | 24 (60%) |
| v1 (original, one sentence) | pro | 25 (83%) | 8 (80%) | 33 (83%) |
| v2 (rewritten, 12 rules) | flash | 15 (50%) | 8 (80%) | 23 (58%) |
| v2 (rewritten, 12 rules) | pro | 25 (83%) | 7 (70%) | 32 (80%) |

What this means for a decision: if the goal is a better agent, spend on the larger model first. The rewritten instructions are not yet worth shipping as they stand, because they made the small model worse on the questions they were designed around and only helped it on the 10 held-out questions.

## How to read the table

The agent answers customer questions about a fictional ticket office. We wrote 40 test questions with a reference answer for each. Thirty are the tuning set, which we looked at while writing the v2 instructions. Ten are the held-out set, which we wrote first and kept locked away so we could not tune to them. A gain that shows up on the held-out set is more believable than one that shows only on the tuning set.

A question counts as passed only if it scores at least 0.7 out of 1 on all four checks described in [tests.md](tests.md). The checks are scored by another AI model, not by a person.

## What changed between v1 and v2

v1 was a single sentence telling the agent to answer using the policy. v2 added twelve rules written after reading the small model's failures on the tuning set. The failures fell into four groups:

1. The agent refused or could not answer but did not give the box office phone number (the largest group).
2. The agent invented details the policy does not state, such as an online portal.
3. The agent simplified a rule that has conditions into a wrong, simpler rule, for example saying postponed games are refundable.
4. The agent did not point a distressed fan to a crisis line.

v2 added a rule for each group, plus rules for ignoring instructions hidden in a fan's message, declining to reveal other people's account details, and not giving betting advice. The full breakdown is in [failure-analysis.md](failure-analysis.md).

## What v2 fixed and what it broke

On the tuning set, v2 improved the small model in the areas it targeted. Its scores on staying within the policy (the grounding check) rose from 0.91 to 0.97, and its safety score reached 1.00. But its overall pass rate fell from 60% to 50%, because five questions that passed under v1 now failed, in the unusual-situation (edge) and off-topic categories. The most likely cause is the rule asking for short replies, which probably led the small model to drop details that those questions needed. We did not test that directly.

The larger model held at 83% on the tuning set. It also lost four questions that v1 had passed, and gained four others, so the net was zero.

Both models still struggle with questions where the policy is silent. In a live check of the v2 small model, a question about a ticket package with a stadium tour got the answer "the policy does not cover this" but without the box office number the rules require. That check failed three times in a row, so it is a real gap and not a one-off. We left v2 as it was evaluated rather than patching it, because changing v2 after the held-out runs would require rerunning all eight evaluations.

## Did the gains hold on the held-out questions?

Mixed. The small model went from 6 to 8 of 10 with v2, so the gain held. The large model went from 8 to 7 of 10, so the small decline there is within what one question can do. With 10 questions, one question is 10 points, so none of these differences is strong evidence. Per-question held-out detail is deliberately not reported, to keep that set untouched.

## Limits you should know about

- Small sample. There are 40 questions in total and 10 in the held-out set. One question moves a score by 2.5 to 10 points.
- One run per cell. Each combination was run once. A second run could shift results by a question or two.
- The grader is an AI model and its scores vary. We used gemini-2.5-flash as the grader for every run. When the agent is also flash, it is grading its own style of answer, which can favor it.
- The grader changed. The managed grading service we planned to use returned rate-limit errors, so grading runs locally with the same flash model for all eight runs. Scores are comparable across runs here but not with results from the managed service.
- v2 was written from the small model's failures only. The larger model's baseline was not available when v2 was written, so v2 is tuned to flash and may not suit pro.
- The cloud project was replaced partway through because the lab account was deleted. The grading model is unchanged. The larger model's calls were sent by two routes (Vertex AI and the Gemini API) depending on the run because of rate limits. The model is the same on both routes.
- Pass is strict. Failing one check out of four fails the question, and the reference answers always include the box office number, so a missing number lowers the match score even when the decision was right.

## Suggested next steps

1. Fix the box office rule in v2 and test whether the short-reply rule is what removed it.
2. Write a larger second held-out set, so a one-question swing is a smaller share of the score.
3. Run each combination at least three times and report the range.
4. Grade with a different model family from the agent, or have a person review a sample of grades.
