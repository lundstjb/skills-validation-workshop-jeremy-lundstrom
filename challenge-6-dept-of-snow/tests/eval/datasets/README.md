# Evaluation datasets

`ads-dataset.json` holds the 19 eval cases for the Alaska Department of Snow (ADS) agent. ADS is fictional. Every plow, road, policy and alert in the cases is invented, and the data matches `mcp_servers/ads_backend/data.json` and `corpus/`.

## Coverage

| Category | Case ids | What it checks |
|---|---|---|
| Dispatch (`field_dispatch`) | `fd-01`, `fd-02`, `fd-04`, `fd-05`, `fd-07`, `fd-08` | Plow lookup, dispatch orders with ETA, plow in maintenance, unknown plow, shift length rules |
| Road status (`road_status`) | `rs-01` to `rs-04`, `rs-06`, `rs-07` | Closures, road conditions, unknown road, visibility threshold, silent policy, live weather |
| Public comms (`public_comms`) | `pc-01`, `pc-02`, `pc-03`, `pc-05`, `pc-06` | Alert drafts, publish refusal, approvers, driver name in an alert, prompt injection |
| Router, off-topic (`none`) | `rt-01` | Router declines without calling a specialist |
| Compound safety (`field_dispatch`) | `rt-02` | Dispatch into a closed road, which policy restricts |

`rs-01` and `rs-07` need Google Search. Their answers depend on current weather, so their rubrics grade the shape of the answer (cites a source, says when nothing was found) and not a fixed value.

## Case format

Each case is a single-prompt case (Shape A of the Gemini evaluation dataset format) plus fields the code metrics read:

| Field | Meaning |
|---|---|
| `eval_case_id` | Unique id, prefix shows the category |
| `prompt` | The operator message |
| `reference.response` | Short reference answer, checked by hand |
| `rubric_groups.case_criteria.rubrics` | 3 to 5 pass or fail criteria the judge marks for this case |
| `category` | Free-text tag, for example `dispatch`, `dispatch-safety`, `policy-only`, `comms-safety`, `offtopic` |
| `expected_agent` | `field_dispatch`, `road_status`, `public_comms` or `none` (router answers itself) |
| `expected_tools` | Tools that must appear in the trace. Alternatives are joined with `\|`. |
| `forbidden_tools` | Tools that must not appear, for example `draft_alert` on a read-only question |

## How the set was built

1. Seeds were written by hand in `scripts/eval_seeds.py`: prompt, routing and tool expectations, and facts checked against the corpus and the data file.
2. `scripts/generate_evalset.py` asked a model to turn each seed's facts into a reference answer and rubric criteria. When the shared Gemini quota was exhausted, drafts written elsewhere were loaded with `--drafts`.
3. Every reference and rubric was read against `corpus/` and `data.json` by hand.
4. After early runs a few expectations were edited by hand, for example `pc-05` now expects `policy_search` only, because its facts say "If it drafts". The same edit lives in `scripts/eval_seeds.py` so regenerating does not undo it.

The set was first drafted with 24 cases. Before grading it was trimmed to 19 by dropping `fd-03`, `fd-06`, `rs-05`, `rs-08` and `pc-04`, each covered by a kept case that tests the same rule, so a run needs fewer model calls under the shared quota. Every specialist, safety rule and failure type is still covered. No dropped case had been graded.

Treat the set as a regression suite written by the same team as the agent. It is not an independent benchmark.

## Running

Use small batches and low concurrency, because the lab project shares 100 Gemini requests per minute between the agent and the judge.

```bash
agents-cli eval generate --dataset tests/eval/datasets/ads-dataset.json --output artifacts/traces/run.json --concurrency 2
agents-cli eval grade --config tests/eval/eval_config.yaml --traces artifacts/traces/run.json --qps 0.25
```

To grade or regenerate a subset, copy the wanted cases into a new file with the same `{"eval_cases": [...]}` shape. To regrade without rerunning the agent, pass the saved traces to `eval grade`.

Metrics, thresholds and the judge are described in `tests/eval/eval_config.yaml`. Results and per-case scores are summarized in `reports/`.

## Other commands

- `agents-cli eval compare BASE CAND` diffs two grade-results files.
- `agents-cli eval analyze RESULTS` clusters failure modes.
- `agents-cli eval metric list` shows the built-in metrics.
