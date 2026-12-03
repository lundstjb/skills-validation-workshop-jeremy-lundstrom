# Old City Stays Concierge (Challenge 2: RAG and Search)

A multi-agent guest concierge built with Google ADK for "Old City Stays", a fictional host of three short-term rentals in Knoxville, Tennessee. A root agent routes each question to one or both of two sub-agents:

- `private_search_agent` retrieves from a private Vertex AI RAG Engine corpus of the host's own documents.
- `google_search_agent` uses Google Search for live information such as weather, game times and events.

Every answer ends with a `Sources:` line.

## How it works

The sub-agents are wrapped as tools (`AgentTool`), so the root agent can call one or both and write a single answer.

- Live topics (weather, event times) go straight to Google Search.
- Questions about the host's properties and policies go to the private corpus first. If the corpus has nothing relevant, public questions fall back to Google Search.
- If the corpus lacks a host-specific fact, the agent says so and gives the guest line. It does not guess.
- Unrelated questions are declined, and the agent never books or quotes prices.

The routing rules are in `app/agent.py`. The corpus is seven synthetic markdown files in `corpus/`.

## Setup

Requires Python 3.12, `uv`, `agents-cli` 1.17 or later, and `gcloud` application default credentials.

```bash
agents-cli install
cp .env.example .env   # set GOOGLE_CLOUD_PROJECT
uv run python -m scripts.create_corpus
```

The script creates the RAG corpus in `us-west1`, uploads `corpus/`, and writes `RAG_CORPUS` to `.env`. It is safe to rerun. New projects can't create RAG Engine corpora in `us-central1` without an allowlist, which is why the region differs.

## Run, test and evaluate

```bash
agents-cli playground     # chat UI at http://127.0.0.1:8080
uv run pytest tests       # unit and integration tests
agents-cli eval run       # 8 cases, ends with RESULT: PASS or FAIL
```

The eval cases cover private-only, live-only, mixed, fallback to search, a missing host fact, an off-topic question and a booking request. They are in `tests/eval/datasets/basic-dataset.json`.

## Playground screenshots

See `../screenshots/` for one screenshot per routing path: private corpus, Google Search, both sources, corpus-first fallback, missing host fact, off-topic and booking declined.
