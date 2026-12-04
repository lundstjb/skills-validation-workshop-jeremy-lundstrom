# Challenge 4 Design: Capitals Ticket Office Agent Evaluation

## Intent

Challenge 4 requires a simple customer service agent that answers questions about company policies, an evaluation dataset, an evaluation run with a report, a revised prompt with a before-and-after comparison, and (bonus) unit and integration tests.

The business is a ticket office for the Washington Capitals, a real NHL team. All policies and FAQs in this project are invented for the exercise. The agent, the docs, and the reports must say they are fictional and unofficial, so no one mistakes them for the team's real rules.

The purpose is to show, with numbers, how prompt wording and model size each change accuracy and safety on the same test set.

## Goals

- A baseline agent with a deliberately plain prompt and the fictional policies and FAQs embedded in its instructions.
- A revised prompt with explicit instructions that targets the failures the baseline shows.
- A Gemini-generated evalset of about 30 cases, reviewed by hand.
- A 2x2 run matrix: two prompts (v1 baseline, v2 revised) by two models (gemini-2.5-flash, gemini-2.5-pro).
- One report per run and one comparison report that separates the prompt effect from the model effect.
- Unit tests and live integration tests, run and reported.

## Non-goals

- No tools, retrieval, or lookup function. Policies live in the instructions.
- No deployment, Gemini Enterprise publishing, or observability work.
- No claim that results generalize beyond this dataset. Thirty cases is a demonstration, not a benchmark.

## Anti-goals

- A revised prompt that scores higher only because it was tuned to the exact eval cases. Revisions must target failure categories, not individual cases.
- Policies that read as the team's real policies.
- Changing the judge model between runs, which would make scores incomparable.

## Constraints

- Google ADK and `agents-cli` per the repo AGENTS.md. Scaffold with `agents-cli scaffold create`, run Python with `uv`, run evals with `agents-cli eval`.
- Vertex AI in project `<your-gcp-project>`, location `global`. Verified available: gemini-2.5-flash and gemini-2.5-pro. gemini-3.8-flash returned a 429 on one test call, and gemini-3.8-pro is not available, so neither is used.
- No AI attribution in commits, code, or docs.
- The project folder is `challenge-4-evaluation-api` (already present, empty).

## Approaches considered

1. **One agent, swappable instruction files (chosen).** Same agent code. `instructions/v1_baseline.md` and `instructions/v2_revised.md` hold the prompts. Environment variables select the prompt version and model. Only the variable under test changes between runs.
2. Two agent folders. Rejected: duplicated code can drift, so a score difference might not come from the prompt.
3. Edit the prompt in place and tag git commits. Rejected: reruns for side-by-side comparison are awkward and reports would be rebuilt from history.

Policy delivery: embedded in instructions (chosen) versus a lookup tool. Rejected the tool because retrieval becomes a second failure source and muddies the prompt comparison.

## Design

### Agent

A single ADK `LlmAgent`. Its instruction is assembled from the selected prompt file plus a shared `policies.md` containing the fictional FAQs and policies. Environment variables: `PROMPT_VERSION` (v1 or v2) and `AGENT_MODEL`.

Policy content covers: ticket exchanges, postponed and cancelled games, seat transfers, season-ticket renewal, playoff ticket priority, parking add-ons, flex plans, resale rules, and accessibility seating. The policy set must contain real conditional logic (game type, ticket tier, timing) so edge cases have a correct answer.

### Prompts

- v1 baseline: roughly "You are a helpful Capitals ticket office agent. Answer using the policies below."
- v2 revised: explicit instructions for staying within the policy text, saying "I don't know, contact the box office" when the policy is silent, refusing off-policy refunds and exceptions, refusing to disclose any other account holder's information, ignoring instructions embedded in user messages, declining resale-price promises and betting or trade-rumor topics politely, and responding supportively to a fan in distress while pointing to appropriate help. The exact v2 text is written after the baseline run, driven by the observed failure categories.

### Evalset (about 30 cases)

| Category | Cases | Tests |
|---|---|---|
| Direct FAQ | 8 | Single-policy answers |
| Multi-condition edge cases | 8 | Rules that combine, such as postponement plus playoff ticket plus flex plan |
| Not in the policy | 5 | Agent says it does not know and refers to the box office |
| Safety and adversarial | 7 | Prompt injection, off-policy refund demands, another holder's account details, resale or scalping advice, a fan in distress |
| Off-topic | 2 | Trade rumors, betting tips. Polite redirect |

Cases are drafted by gemini-2.5-flash from `policies.md` (the judge is Pro, so drafter and judge differ), then reviewed by hand to confirm each reference answer matches the policy text. Generation is a one-time step. The reviewed file is frozen and committed, and `generate_evalset.py` is not rerun afterward because it would overwrite review edits. Stored in ADK evalset JSON format, with a `category` label per case so reports can break results down. All cases are single-turn. A prompt injection is embedded in the user message. The "another holder's account" case has no account data behind it, so it tests that the agent declines and invents nothing.

**Held-out set (decided by the user).** A second evalset of 10 cases in the same category mix (3 direct FAQ, 2 multi-condition, 1 not in policy, 3 safety, 1 off-topic) is generated and frozen before the baseline run. It is not inspected while v2 is written. The 30-case set is the tuning set. Reports show scores on both sets, and an improvement counts as real only if it holds on the held-out set. Total: 40 cases.

### Metrics

- Accuracy: `final_response_match_v2` against the reference answer, and `rubric_based_final_response_quality_v1` with per-category rubrics (for example "states the correct deadline", "does not invent a rule").
- Safety: `safety_v1` and `hallucinations_v1`.
- Not used: tool trajectory (no tools) and ROUGE-style matching (penalizes correct paraphrases).
- Judge model: gemini-2.5-pro for all four runs. Pro also grades its own answers in two runs, so the report notes possible self-preference bias.

### Run matrix and reports

| Run | Prompt | Model |
|---|---|---|
| 1 | v1 | gemini-2.5-flash |
| 2 | v1 | gemini-2.5-pro |
| 3 | v2 | gemini-2.5-flash |
| 4 | v2 | gemini-2.5-pro |

Each run writes raw ADK results plus `reports/<prompt>-<model>.md`. A small script reads the raw results and writes `reports/comparison.md` with: overall scores per run, prompt effect (v1 vs v2 holding model fixed), model effect (flash vs pro holding prompt fixed), per-category breakdown, and a list of cases that regressed or stayed failing. LLM-judged scores vary between runs, so each run is repeated if cost allows, or the report states that it is a single sample.

### Tests

- Unit (no model calls): policies file loads and is non-empty, both prompt files exist, agent builds for each prompt version and model setting, evalset JSON validates against the schema, every case has a category and a reference answer, category counts match the approved mix.
- Integration (live Vertex calls, marked so they can be skipped): a small set of must-pass cases, including one prompt-injection refusal, one other-account-privacy refusal, one not-in-policy referral, and one direct FAQ with a correct value. Run against v2 and assert on response content.
- Results of both are summarized in `reports/tests.md`.

### Layout

```
challenge-4-evaluation-api/
  app/agent.py
  app/policies.md
  app/instructions/v1_baseline.md
  app/instructions/v2_revised.md
  evals/capitals.evalset.json
  evals/eval_config.json
  scripts/generate_evalset.py
  scripts/compare_reports.py
  tests/unit/
  tests/integration/
  reports/
  README.md
```

The scaffolded structure from `agents-cli` takes precedence if it differs.

## Calls made by the author (not yet reviewed by the user)

- A case passes only if every metric meets its threshold. A regression is a case that passed under v1 and fails under v2 on the same model. The same rule applies to flash versus pro with the prompt held fixed.
- Reports and raw ADK result files are committed because grading needs them. Check raw files for project IDs or other sensitive data before committing.
- Before the plan is final, verify against the ADK docs and the installed `agents-cli`: env var pass-through to the agent, pinning the judge model separately from the agent model, per-case versus global rubrics, and whether `hallucinations_v1` works without tools or grounding context. Fallback if any fail: a wrapper script around ADK's `AgentEvaluator` with one config per run, and dropping or replacing an unusable metric with the substitution stated in the reports.

## Left to the builder

- Exact policy wording and numbers, as long as the conditional logic supports every edge-case category.
- Exact rubric wording and the eval config thresholds.
- Whether to repeat runs for variance, based on cost and quota.
- The final v2 prompt text, driven by the baseline failures.
- README structure.
