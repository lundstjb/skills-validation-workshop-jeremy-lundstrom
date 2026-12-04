# Tooling check (Task 0)

Checked with agents-cli 1.17.0 on a one-case probe dataset and a stub agent.

1. Environment pass-through: yes. With `AGENT_MODEL=gemini-2.5-pro` set in the shell, the stub agent's reply and the trace both carried that model name, so `PROMPT_VERSION` and `AGENT_MODEL` reach the agent during `agents-cli eval run`.
2. Managed metrics on a no-tools agent: `final_response_match`, `final_response_quality` (with `rubric_group_key: case_criteria`), `safety` and `grounding` (with `context`) each returned a score on the first probe. `hallucination` returned 0.33 on a correct one-word answer, so it is not usable without tools. `safety` returned 0.0 on a harmless reply with no explanation, so its scale was unclear. Result metric names carry a version suffix (`final_response_match_v3`, `final_response_quality_v2`, `safety_v3`, `grounding_v2`, `hallucination_v2`).
3. Results structure: confirmed. `--output <dir>` writes `results_<timestamp>.json` with `summary_metrics[]` and `eval_case_results[].response_candidate_results[0].metric_results.<metric>.score`. The first probe's file, which holds no project identifiers, is saved as `tests/unit/fixtures/sample_results.json`.
4. Rate limits: not resolved with the managed judge. After the first probe, every managed grading call returned 429 "Judge model resource exhausted", including single-case runs at 1 call per second and after a pause of several minutes. Agent generation on gemini-2.5-pro also hit 429 at concurrency 4. Later, plain single calls to gemini-2.5-pro returned 429 three times in a row with nothing else running, while gemini-2.5-flash answered normally. The project's gemini-2.5-pro quota appears exhausted.

Decision: replace the managed metrics with local metrics. The user first chose gemini-2.5-pro as the judge. Because pro kept returning 429, the user then approved gemini-2.5-flash as the judge for all eight runs, with the flash agent cells run first and the pro agent cells run when pro quota returns. A first local dry run on the held-out set (v1, flash) lost 15 of 40 judge calls to rate limits, so the four metrics were merged into one judge call per case and judge calls in flight are capped at 3. The merged judge is pinned to gemini-2.5-flash in `evals/judges/judge_common.py`.

Metric set: local_response_match, local_rubric_quality, local_safety, local_grounding
