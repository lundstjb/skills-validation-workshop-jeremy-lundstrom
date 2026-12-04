# skills-validation-workshop-jeremy-lundstrom

Work from the Google Partner Development Sprint Mission-Ready AI Skills workshop: six challenges that build, evaluate and deploy agents. Each challenge folder has its own README with setup details.

Stack for all six: Google ADK (Python), `agents-cli` and `uv`. Most challenges need Google Cloud application default credentials. Run commands from the project folder listed below.

| Challenge | What it is | Entry point |
|---|---|---|
| [1. Multi-agent workflow](challenge-1-multi-agent-workflow/trip-planner/) | Trip planner: a router, parallel search agents (destination, flights, hotels, points), a planner, a validator and a human approval step. | `agents-cli playground`, `agents-cli eval run` |
| [2. RAG and search](challenge-2-rag-and-search/challenge-2-rag/) | Concierge for a fictional rental host. It answers from a private Vertex AI RAG corpus and from Google Search. | `agents-cli playground`, `agents-cli eval run` |
| [3. MCP integration](challenge-3-mcp-integration/challenge-3-mcp/) | The same concierge, with tools from a custom Python MCP server and Google's hosted Maps MCP server. | `agents-cli playground`, `uv run pytest tests/unit` |
| [4. Evaluation](challenge-4-evaluation-api/) | Scores a ticket office agent on 40 questions across three instruction sets and two models. Findings are in `reports/analysis.md`. | `scripts/run_eval.sh v2 gemini-2.5-flash tuning` |
| [5. Deployment](challenge-5-deployment/) | The challenge 4 agent deployed to Agent Runtime and registered in Gemini Enterprise. | `agents-cli playground`, `uv run pytest tests/unit` |
| [6. Department of Snow](challenge-6-dept-of-snow/) | Storm operations agent. A router hands requests to three specialists that use MCP data, policy retrieval and Google Search. It drafts public alerts but never publishes them. | `agents-cli playground`, `agents-cli eval generate` then `agents-cli eval grade` |

Screenshots of the agents running are in the `screenshots/` folder of challenges 1, 2, 3, 5 and 6. Challenge 4 has none because it produces reports, not a chat interface.

The ticket office, rental host and snow department are fictional. All data in these projects is invented for training.
