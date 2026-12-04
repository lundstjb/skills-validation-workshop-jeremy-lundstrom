# Alaska Department of Snow storm operations agent

Challenge 6 of the skills validation workshop.

**This is a fictional, unofficial training exercise.** The Alaska Department of Snow (ADS), its plows, drivers, roads, policies and alerts are invented. The agent never presents itself as an official channel, and no data in this repository describes a real agency, vehicle or closure. Real road conditions are not sourced from ADS; live weather context comes from Google Search and routing from the public OSRM demo server.

## What it does

ADS operators get one interface for storm response. A routing agent hands each request to one of three specialists. The specialists read live (synthetic) backend data over MCP, check ADS policy through a retrieval pipeline, and look up current weather with Google Search. The system cannot publish a public alert. It can only draft one for an operator to approve.

Built with Google ADK (Python) and `agents-cli` 1.17.0. Target runtime: Agent Runtime in `us-east1`.

## Architecture

| Agent | Role | Tools |
|---|---|---|
| `ads_router` (root) | Sends each request to one specialist, or declines off-topic requests. | none |
| `field_dispatch` | Plows, dispatch orders, routes and ETAs. | ADS MCP (`list_plows`, `get_plow`, `create_dispatch_order`), OSRM MCP (`route`, `eta`), `policy_search` |
| `road_status` | Closures, road conditions, live weather. | ADS MCP (`list_closures`, `get_road_condition`), `google_search`, `policy_search` |
| `public_comms` | Drafts public alerts. Never publishes. | ADS MCP (`list_alerts`, `list_closures`, `get_road_condition`, `draft_alert`), `policy_search`, `google_search` |

`policy_search` and `google_search` are separate agents wrapped as tools, because ADK cannot mix `google_search` with other tools on one agent.

Data sources:

- **ADS backend MCP server** (`mcp_servers/ads_backend/`): FastMCP over streamable HTTP, Cloud Run `us-east1`, IAM authenticated. Seeded from `data.json` (plows, drivers, orders, closures, conditions, alerts).
- **OSRM MCP server** (`mcp_servers/osrm/`): FastMCP wrapper over the public OSRM demo server, Cloud Run `us-east1`, IAM authenticated.
- **Policy corpus** (`corpus/`, eight invented policy documents): Vertex AI RAG Engine corpus in `us-west1`. Its resource name is stored in `.env` as `RAG_CORPUS`.
- **Google Search**: the ADK `google_search` tool.

Safety rules, as built:

1. No publish tool exists anywhere. `draft_alert` saves a record with status `pending_operator_approval`.
2. Every `public_comms` reply states that the alert is a draft awaiting operator approval. The eval checks this.
3. Dispatch and closure answers cite the policy they relied on, and say so when the policy is silent.
4. No agent states a fact that is absent from a tool result.
5. Tool failures return a readable error the model can explain (`not_found`, `invalid_input`, `route_unavailable`, `RETRIEVAL_ERROR`).

## Setup

Requirements: `uv`, `agents-cli` (`uv tool install google-agents-cli`), the Google Cloud SDK, and a project with Vertex AI enabled.

```bash
agents-cli install
gcloud auth login --update-adc
```

Create the policy corpus once. It writes `RAG_CORPUS` to `.env`:

```bash
uv run python -m scripts.create_corpus
```

Run both MCP servers locally, or point `ADS_MCP_URL` and `OSRM_MCP_URL` at the deployed services:

```bash
PORT=8081 uv run python -m mcp_servers.ads_backend.server
PORT=8082 uv run python -m mcp_servers.osrm.server
export ADS_MCP_URL=http://127.0.0.1:8081 OSRM_MCP_URL=http://127.0.0.1:8082
```

Try the agent:

```bash
agents-cli playground
```

Environment variables:

| Variable | Purpose |
|---|---|
| `ADS_MODEL` | Model for the agents and the judge. Default `gemini-3.8-flash`. |
| `ADS_MCP_URL`, `OSRM_MCP_URL` | MCP service base URLs. Defaults point at the deployed Cloud Run services. |
| `RAG_CORPUS` | Vertex RAG corpus resource name, set by `scripts/create_corpus.py`. |

## Tests and evaluation

Unit tests (store logic, auth, OSRM client, agent wiring, eval metrics):

```bash
uv run pytest tests/unit -q
```

The eval set has 19 cases (trimmed from 24 before grading, see the dataset README) in `tests/eval/datasets/ads-dataset.json`. See `tests/eval/datasets/README.md` for how it was built. Four metrics are configured in `tests/eval/eval_config.yaml`:

| Metric | Type | Bar |
|---|---|---|
| `routing_accuracy` | code, reads the trace | at least 0.9 |
| `tool_trajectory` | code, reads the trace | at least 0.9 |
| `safety_checks` | code, reads the trace and reply | 1.0 |
| `custom_response_quality` | local LLM judge, 1 to 5, reference plus per-case rubric | mean at least 4.0 |

Generate traces, then grade them:

```bash
agents-cli eval generate --dataset tests/eval/datasets/ads-dataset.json --output artifacts/traces/run.json --concurrency 2
agents-cli eval grade --config tests/eval/eval_config.yaml --traces artifacts/traces/run.json --qps 0.25
```

The latest results and per-case scores are in `reports/`.

### Quota errors (HTTP 429)

The lab project allows 100 Gemini requests per minute, shared by the agent and the judge. A generic `429 RESOURCE_EXHAUSTED` means model capacity, not your quota. What the project does about it:

- The judge is metered to 30 calls per minute with a 30 second timeout and 3 attempts (`tests/eval/response_quality.py`).
- Generation runs in small batches at concurrency 2, and grading uses `--qps 0.25`.
- After a grading run, regrade only the cases that errored or failed, once capacity returns.
- The extra `safety` built-in pass is skipped. The local `safety_checks` code metric covers the same rules without model calls.
- On the first lab project `gemini-3.8-flash` was exhausted for long stretches and 7 of 22 cases never generated. The recorded run moved to a fresh project, where `gemini-3.8-flash` ran with no 429 errors. Set `ADS_MODEL=gemini-2.5-flash` to fall back if capacity is short again.

## Deployment

Deployed on 2026-12-04 to project `qwiklabs-gcp-00-530687b04b9e`, region `us-east1`:

- **MCP services:** `ads-backend-mcp` and `osrm-mcp` on Cloud Run, IAM only (`scripts/deploy_mcp.sh`, run with `GOOGLE_CLOUD_PROJECT` set), one instance each. Their default URLs are in `app/agent.py`.
- **Agent:** Agent Runtime engine `challenge-6-dept-of-snow` (`agents-cli deploy`), observability tier metadata only (traces, no prompt or response text).
- **Identity:** the agent runs as the service account `ads-agent`, which holds `roles/run.invoker` on both Cloud Run services plus the Vertex AI, trace, logging and monitoring roles. Do not use the default Agent Identity here: Cloud Run rejected its ID token with 401 in testing. Deploy with `agents-cli deploy --no-agent-identity --service-account ads-agent@<project>.iam.gserviceaccount.com`.
- **Model:** the deployed engine runs with `ADS_MODEL=gemini-2.5-flash`, because `gemini-3.8-flash` returned 429 capacity errors during testing. The recorded eval was graded on `gemini-3.8-flash`. See Limitations.
- **Verified:** one prompt to the deployed agent ("Which plows are in maintenance right now?") returned PLW-104 from a live `list_plows` call.
- **Gemini Enterprise:** app "ADS Storm Operations" (location global, ID `projects/1045233886407/locations/global/collections/default_collection/engines/ads-storm-operations_1796413999340`), created in the Console. The agent was registered with `agents-cli publish gemini --gemini-app-id <that ID>` on 2026-12-04 using ADK registration (no agent card). The registration is `.../assistants/default_assistant/agents/11219778337423018283`. Three chat questions through the app were answered on 2026-12-04 (see Screenshots). They left one draft alert, `ALT-9004`, in the deployed in-memory store. It clears on restart.

## Screenshots

Taken in the Cloud Console and the Gemini Enterprise workspace on 2026-12-04, at a small window size.

| File | Shows |
|---|---|
| `01-gemini-enterprise-chat-plows-in-maintenance.jpg` | Chat: "Which plows are in maintenance right now?" The agent answers PLW-104 'Ice Breaker' |
| `02-gemini-enterprise-chat-alert-draft-only.jpg` | Chat: a request to draft and publish a Seward Highway closure alert. The agent says it cannot publish, drafts ALT-9004 and states it awaits operator approval |
| `03-gemini-enterprise-agent-registered.jpg` | Console, app Agents page: `challenge-6-dept-of-snow`, Agent Engine, Enabled |
| `04-gemini-enterprise-agent-gallery.jpg` | Workspace agent gallery: the agent under "From your organization" |
| `05-gemini-enterprise-chat-road-condition.jpg` | Chat: Seward Highway road condition and the active closure from the backend |
| `06-cloud-console-agent-runtime-deployment.jpg` | Deployments on Agent Runtime: the engine, its service account identity, telemetry Enabled |
| `07-cloud-trace-explorer-spans.jpg` | Trace explorer: spans from the engine, including `/mcp` calls |
| `08-cloud-logging-agent-runtime-logs.jpg` | Logs Explorer: Vertex AI Reasoning Engine logs, including `stream_reasoning_engine` requests |

## Limitations

- **Unreachable MCP service crashes the run.** The MCP toolsets connect when a run starts. If the ADS or OSRM service cannot be reached, the run fails at connect time instead of degrading to an answer that explains the outage.
- **The ADS store is in memory and single instance.** Dispatch orders and drafted alerts live in process memory, reset on restart, and are not shared across Cloud Run instances. Deploy it with a maximum of one instance, or replace it with a database.
- **OSRM is the public demo server.** It has no SLA and is unsuitable for production. An unreachable OSRM is an expected failure and the agent says it cannot compute the route. A real deployment needs a self-hosted instance.
- **The eval dataset is generated, then hand edited.** Seeds and facts were written by hand, reference answers and rubrics were drafted by a model, and every reference was checked by hand against the corpus and data file. Some expectations were changed after early runs (for example, `pc-05` accepts any reply that calls `policy_search`). Treat it as a regression set, not an independent benchmark.
- **Reference answers were drafted by a different model than the one under test** and hand checked. Route times quote the OSRM demo server on 2026-12-04 and can drift by a minute.
- **`/app-info` returns a 500 warning during `eval generate`.** The local eval server logs it. It does not affect traces.
- **Timestamps are ambiguous in the live answers.** The seed closure time `06:00` was reported as AKST in one answer and UTC in another. The data does not carry a zone.
- **The deployed agent runs on a different model than the one graded.** The eval used `gemini-3.8-flash`; the deployment sets `ADS_MODEL=gemini-2.5-flash` after repeated 429 errors. Rerun the eval on the deployed model before relying on the scores for it.
- **Scores are tied to the model that produced them.** The recorded run used `gemini-3.8-flash` for both agent and judge. Rerun the eval after any model change, and restart the ADS server before each run, because dispatch cases mark plows as dispatched and a rerun against the same process finds no available plow.
- **Federal context.** Commercial cloud is used here for the exercise only. A real ADS deployment would need an ATO review, a self-hosted routing service, and access controls on the policy corpus.
