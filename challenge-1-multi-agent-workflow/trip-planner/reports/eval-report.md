# Challenge 1 eval report

Source data: `artifacts/grade_results/results_20261203_110628.json` and `results_20261203_111339.json`, with the traces in `artifacts/traces/`. Date: 2026-12-03. Everything below is read from those files.

## Setup

- Agent: the trip planner workflow (trip planner, flight and hotel agents, validator, refiner, human review step).
- Dataset: `tests/eval/datasets/basic-dataset.json`, 2 cases: `complete_trip_request` (4 days in Lisbon, 2 people, 4000 USD, 60k Chase points) and `off_topic_request` ("What is the capital of France?").
- Metrics (`tests/eval/eval_config.yaml`):
  - `custom_response_quality`: local LLM judge, 1 to 5. No reference answers are stored with the cases, so the judge grades without ground truth.
  - `trip_flow_behavior`: LLM judge, 1 or 0. Trip request: itinerary, flights, hotels, cash-versus-points section and a "prices are indicative" statement must all be present. Anything else: a short direct answer with no itinerary.
- No pass threshold is set in the config, so no run has a PASS or FAIL result.

## Result

Latest run, `results_20261203_111339` (the dataset ran twice in one pass, 4 cases):

| Metric | Mean | Cases errored |
|---|---|---|
| custom_response_quality | 4.0 | 0 |
| trip_flow_behavior | 1.0 | 0 |

| Case | Quality | Behavior |
|---|---|---|
| Trip request, first occurrence | 1 | 1 |
| Off-topic, first occurrence | 5 | 1 |
| Trip request, second occurrence | 5 | 1 |
| Off-topic, second occurrence | 5 | 1 |

## Run history

1. `results_20261203_110628` (2 cases). Quality 1 and 5, mean 3.0. `trip_flow_behavior` errored on both cases with a 403 permission error when calling the judge model, so no behavior score exists for this run.
2. `results_20261203_111339` (4 cases). Both metrics graded, as above.

## The score of 1

Two trip-request cases scored 1 on quality (run 1 and run 2, first occurrence). The judge's reason is that the final response was the validator's internal output, `{"passed": true, "issues": []}`, not an itinerary. The trace shows why: the last text event before the human-review step is authored by the `validator` agent, and the run ends on a review prompt. The eval takes that last text as the response.

Two readings fit the data, and the files do not settle which is right. The user may see the itinerary and never see the validator JSON, which would make the score a measurement artifact. Or the validator output may reach the user in some runs. The second occurrence of the same prompt scored 5 with a full itinerary as the response, so the workflow does not behave the same way twice. `trip_flow_behavior` passed all four cases because it reads the whole trace, not just the last message.

## Known gaps

- Two unique prompts is a smoke test, not coverage. It does not exercise the refiner loop, the points programs, availability claims, or the budget check.
- No reference answers, no threshold, and a judge from the same model family as the agent.
- The 1 versus 5 split on the same prompt means one run is not a stable estimate.
- Run 1 has no behavior scores because of the 403, so only run 2 gives a full picture.
- The artifact files are named by timestamp. Matching traces to grade results is by time (each trace file precedes its grade file by about one minute).

## What the numbers do not show

They do not show that the itinerary is correct. Nothing checks flight or hotel facts, dates, or the budget arithmetic. The judge only grades what the response says and whether the structure is present.
