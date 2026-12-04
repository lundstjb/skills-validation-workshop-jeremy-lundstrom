# Run report: prompt v3, gemini-2.5-flash, heldout set

This project is a fictional, unofficial demonstration. Policies and results do not describe any real ticket office.

- Prompt: v3
- Model: gemini-2.5-flash
- Dataset: heldout (10 cases)
- Metric mapping and judge note: see [comparison.md](comparison.md).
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
