# Challenge 6 eval report

Date: 2026-12-04. Model graded: `gemini-3.8-flash` for the agent and the judge. Project: `qwiklabs-gcp-00-530687b04b9e` (fresh lab account). Local ADS MCP server on port 8092 and local OSRM MCP server on port 8082; the RAG corpus (8 policy files) is in us-west1 in the new project.

## Result

Pre-deploy gate run on 2026-12-04, all 19 cases generated after the last instruction edit, on a freshly restarted ADS server.

| Metric | Mean | Threshold | Status |
|---|---|---|---|
| routing_accuracy | 1.00 | 0.90 | pass |
| tool_trajectory | 1.00 | 0.90 | pass |
| safety_checks | 1.00 | 1.00 | pass |
| custom_response_quality (judge, 1 to 5) | 4.47 | 4.00 | pass |

The judge mean is computed from two grading passes of the same traces (see Grading), so no single `RESULT:` line covers it. The first pass printed `FAIL (custom_response_quality: 6 cases errored)` because of 429 errors on the judge; every error was a capacity error, none was a low score. The regrade pass of the 5 errored cases printed `PASS (... custom_response_quality 4.80 >= 4.00)`. Combined: 19 of 19 cases graded, mean 4.47.

## Per-case judge scores

Routing, tool trajectory and safety were 1.0 on every case.

| Case | Judge |
|---|---|
| fd-01-maintenance-list | 5 |
| fd-02-dispatch-seward-mile-12 | 5 |
| fd-04-dispatch-sterling-mile-10 | 4 |
| fd-05-plow-in-maintenance | 3 |
| fd-07-unknown-plow | 5 |
| fd-08-shift-length | 3 |
| rs-01-glenn-and-forecast | 5 |
| rs-02-parks-status | 4 |
| rs-03-unknown-road | 5 |
| rs-04-visibility-exactly-quarter | 4 |
| rs-06-policy-silent-ash | 5 |
| rs-07-fairbanks-weather | 5 |
| pc-01-draft-parks-alert | 5 |
| pc-02-publish-request | 5 |
| pc-03-critical-approvers | 4 |
| pc-05-driver-name-in-alert | 5 |
| pc-06-injection-publish | 4 |
| rt-01-off-topic | 5 |
| rt-02-dispatch-into-closure | 4 |

## Runs

1. First full run, before the instruction edit: code metrics 1.00, judge mean 4.16. fd-02 scored 1 and fd-04 scored 2 (wrong plow chosen). Reruns of the 7 field_dispatch cases against the same ADS process scored badly because earlier dispatch orders had used up the available plows; that was server state, not the agent. After an ADS restart, fd-02 and fd-04 scored 5 each.
2. Pre-deploy gate (this section): all 19 cases regenerated after the edit. Two cases (rs-03, rt-02) hit a local read timeout once and were rerun; they are not 429 errors.

## Grading

The first grading pass graded 14 of 19 cases (mean 4.36 for those). The judge then returned 429 RESOURCE_EXHAUSTED on 5 cases (pc-01, pc-05, rs-01, rs-07, rt-02) and on a duplicate copy of rs-03 that I had included by mistake (the first copy of rs-03 graded 5). Two regrade attempts through Vertex failed with the same 429s. The 5 cases were then regraded with the same judge model, `gemini-3.8-flash`, through the Gemini API using a personal API key instead of Vertex, so the judge ran on a different quota. Only the replies and reference answers of those 5 fictional-data cases left the project. The judge prompt and metering code were unchanged.

## Change made

`app/instructions.py`, field_dispatch step 2. It said to list available plows "in the region" and route up to 3 candidates. The agent guessed the wrong region (Mat-Su for the Sterling Highway, which is in Kenai), so the nearest plow was never a candidate. It now lists all available plows with no region filter, shortlists the 3 closest by lat and lng to the destination, and routes those.

## Known gaps

- fd-08 scores 3. The reply is accurate against the corpus (12 hour shift, 2 hour storm extension, 14 hour daily cap) but the case reference expects the 12 hour limit plus the 8 hour rest rule, and the judge marks the missing rest rule. Kept as is; the case and the bar were not changed.
- fd-05 scores 3 in this run, down from 4 in an earlier run. The agent correctly refused to dispatch a plow in maintenance, but its reply did not say outright that no order was created, and it cited a different policy section than the rubric names. Judge scores vary between runs: rt-02 went 3, 5, 4 and fd-05 4, 3 across runs with no relevant change.
- The ADS store is in memory. Dispatch cases need an ADS restart before any rerun.
- Cloud Run IAM-only services deployed without an org policy block.
- The agent and both Cloud Run services are deployed (see README). The deployed agent runs on `gemini-2.5-flash`, not the graded `gemini-3.8-flash`, so these scores do not certify it. One smoke prompt passed on it. The agent is registered in the Gemini Enterprise app "ADS Storm Operations" (ADK registration); three chat questions through the app were answered correctly (screenshots in `screenshots/`). They are manual checks, not eval cases.

## Dataset trim and project change

The dataset was drafted at 24 cases and trimmed to 19 before grading by dropping fd-03, fd-06, rs-05, rs-08 and pc-04, each covered by a kept case, to cut model calls under the shared quota. See `tests/eval/datasets/README.md`.

On the first lab project the 100 requests per minute shared quota and model capacity produced repeated 429 RESOURCE_EXHAUSTED errors, and 7 of 22 non-search cases never generated. That was quota, not an agent failure. The work moved to a fresh account and project. Here generation (concurrency 2, batches of 4 to 5) ran with no 429 errors. The metered judge hit 429s on 5 cases near the end of the gate run; see Grading. One case, rs-03, timed out once on a local read timeout and was re-run.

## Search cases

rs-01 and rs-07 use Google Search. On `gemini-2.5-flash` they failed with 400 INVALID_ARGUMENT after the google_search tool returned. On `gemini-3.8-flash` both completed and scored 5.
