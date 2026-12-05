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
- **OSRM MCP server** (`mcp_servers/osrm/`): FastMCP wrapper over the public OSRM demo server, Cloud Run `us-east1`, IAM authenticated. It replaces the Google Maps MCP server named in the challenge requirements, as directed by the workshop proctor.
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

The agent is deployed to Agent Runtime in `us-east1` and registered in Gemini Enterprise. Project, services, service account commands, registration IDs and screenshots are in [DEPLOYMENT.md](DEPLOYMENT.md). The deployed engine runs `gemini-2.5-flash` while the recorded eval was graded on `gemini-3.8-flash`, so the scores do not certify the deployed model (details in [DEPLOYMENT.md](DEPLOYMENT.md#model-mismatch)).

## Screenshots

See [screenshots/](screenshots/) for the Gemini Enterprise chats (plows in maintenance, draft-only alert, road condition), the agent registration and gallery, the Agent Runtime deployment, Cloud Trace spans and Cloud Logging output. [DEPLOYMENT.md](DEPLOYMENT.md#screenshots) describes each file.

## Limitations

- **Unreachable MCP service crashes the run.** The MCP toolsets connect when a run starts, so an unreachable ADS or OSRM service fails the run instead of producing an answer that explains the outage.
- **The ADS store is in memory and single instance.** Dispatch orders and drafted alerts reset on restart and are not shared across Cloud Run instances. Deploy with a maximum of one instance, or replace it with a database.
- **OSRM is the public demo server.** It has no SLA and is unsuitable for production. A real deployment needs a self-hosted instance.
- **The eval set is a regression set, not a benchmark.** Seeds, references and rubrics were drafted partly by a model and hand checked, and some expectations changed after early runs. Route times quote the demo server on 2026-12-04 and can drift by a minute.
- **Scores are tied to the model that produced them.** Rerun the eval after any model change. Restart the ADS server before each run, because dispatch cases mark plows as dispatched and a rerun against the same process finds no available plow.
- **Federal context.** Commercial cloud is used here for the exercise only. A real ADS deployment would need an ATO review, a self-hosted routing service, and access controls on the policy corpus. Seed closure times carry no time zone.
