# Deployment record

Deployment facts for the Alaska Department of Snow (ADS) storm operations agent. This is a fictional, unofficial training exercise. See [README.md](README.md) for setup, tests and limitations.

## Model mismatch

The deployed engine runs `ADS_MODEL=gemini-2.5-flash`, because `gemini-3.8-flash` returned 429 capacity errors during testing. The recorded eval was graded on `gemini-3.8-flash`, for both the agent and the judge. The recorded scores therefore do not certify the deployed model. Rerun the eval on the deployed model before relying on the scores for it.

## Deployed resources

Deployed on 2026-12-04 to project `qwiklabs-gcp-00-530687b04b9e`, region `us-east1`.

- **MCP services:** `ads-backend-mcp` and `osrm-mcp` on Cloud Run, IAM only (`scripts/deploy_mcp.sh`, run with `GOOGLE_CLOUD_PROJECT` set), one instance each. Their default URLs are in `app/agent.py`. `osrm-mcp` stands in for the Google Maps MCP server, as directed by the workshop proctor.
- **Agent:** Agent Runtime engine `challenge-6-dept-of-snow` (`agents-cli deploy`), observability tier metadata only (traces, no prompt or response text).
- **Identity:** the agent runs as the service account `ads-agent`, which holds `roles/run.invoker` on both Cloud Run services plus the Vertex AI, trace, logging and monitoring roles. Do not use the default Agent Identity here: Cloud Run rejected its ID token with 401 in testing. Deploy with `agents-cli deploy --no-agent-identity --service-account ads-agent@<project>.iam.gserviceaccount.com`.
- **Model:** `ADS_MODEL=gemini-2.5-flash`. See Model mismatch above.

## Gemini Enterprise

The app "ADS Storm Operations" (location global) was created in the Console. Its ID is `projects/1045233886407/locations/global/collections/default_collection/engines/ads-storm-operations_1796413999340`.

On 2026-12-04 the agent was registered with the following command, using ADK registration (no agent card):

```bash
agents-cli publish gemini --gemini-app-id <that ID>
```

The registration is `.../assistants/default_assistant/agents/11219778337423018283`.

## What was verified

- One prompt to the deployed agent ("Which plows are in maintenance right now?") returned PLW-104 from a live `list_plows` call.
- Three chat questions through the Gemini Enterprise app were answered on 2026-12-04 (see Screenshots). They left one draft alert, `ALT-9004`, in the deployed in-memory store until restart.

## Screenshots

Taken in the Cloud Console and the Gemini Enterprise workspace on 2026-12-04, at a small window size. The files are in [screenshots/](screenshots/).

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
