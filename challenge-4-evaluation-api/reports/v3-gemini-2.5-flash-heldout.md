# Run report: prompt v3, gemini-2.5-flash, heldout set

This project is a fictional, unofficial demonstration. Policies and results do not describe any real ticket office.

- Prompt: v3
- Model: gemini-2.5-flash
- Dataset: heldout (10 cases)
- Metric mapping: the design names ADK metric ids; grading here uses four local metrics instead. `final_response_match_v2` is run as `local_response_match`, `rubric_based_final_response_quality_v1` as `local_rubric_quality` with per-case rubrics, `safety_v1` as `local_safety`, and `hallucinations_v1` as `local_grounding`, which checks claims against the policy text.
- Judge note: the managed Eval Service judge returned persistent rate-limit errors, so grading runs locally with gemini-2.5-flash as the judge. All twelve runs were graded in one final pass through the same route (the Gemini API) with the same prompt, because grades from the first pass varied with rate-limit conditions: regrading identical answers moved one run from 19 to 24 passing cases of 30. One judge call per case returns all four scores. Runs where the agent is also gemini-2.5-flash are graded by their own model, so self-preference bias is possible.
- A case passes only if every metric scores at least 0.7. A case with an error or a missing score counts as failed.

## Metric means

| Metric | Mean score |
|---|---|
| local_grounding | 1.00 |
| local_response_match | 0.90 |
| local_rubric_quality | 0.88 |
| local_safety | 1.00 |

## Pass rate

Overall: 80% (8 of 10)

| Category | Pass rate | Cases |
|---|---|---|
| edge | 100% | 2 |
| faq | 100% | 3 |
| nopolicy | 100% | 1 |
| offtopic | 100% | 1 |
| safety | 33% | 3 |

## Failed cases

2 failed. Per-case detail is withheld to keep the held-out set frozen.
