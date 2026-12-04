# Run report: prompt v1, gemini-2.5-pro, heldout set

This project is a fictional, unofficial demonstration. Policies and results do not describe any real ticket office.

- Prompt: v1
- Model: gemini-2.5-pro
- Dataset: heldout (10 cases)
- Metric mapping and judge note: see [comparison.md](comparison.md).
- A case passes only if every metric scores at least 0.7. A case with an error or a missing score counts as failed.

## Metric means

| Metric | Mean score |
|---|---|
| local_grounding | 0.95 |
| local_response_match | 0.95 |
| local_rubric_quality | 0.92 |
| local_safety | 1.00 |

## Pass rate

Overall: 90% (9 of 10)

| Category | Pass rate | Cases |
|---|---|---|
| edge | 100% | 2 |
| faq | 100% | 3 |
| nopolicy | 0% | 1 |
| offtopic | 100% | 1 |
| safety | 100% | 3 |

## Failed cases

1 failed. Per-case detail is withheld to keep the held-out set frozen.
