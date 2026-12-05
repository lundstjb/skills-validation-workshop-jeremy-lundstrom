# trip-planner

A trip-planning agent built with Google ADK. It takes a trip request, researches it in parallel with Google Search, writes an itinerary, checks the itinerary, and asks the user to approve it. The model is `gemini-3.8-flash`.

The challenge asked for an ADK project named `challenge-1-workflows`. This project is named `trip-planner`, after its use case. The name was kept as is, because renaming it would change the package configuration.

The agent is a graph workflow defined in `app/agent.py`. It prices nothing live. Every flight, hotel and points figure is an indicative estimate from web search, and the output says so.

## Agent flow

| Step | Node | What it does |
|---|---|---|
| 1 | `router_agent` | Decides if the message is a trip request. Other messages get a short direct reply and the run ends. |
| 2 | `parse_agent`, `check_trip` | Extracts origin, destination, dates, travelers, budget, preferences and points programs. |
| 3 | `ask_missing` | If origin, destination or dates are missing, asks the user and parses again. |
| 4 | `research_agent`, `flight_agent`, `hotel_agent`, `points_agent` | Run in parallel, each with `google_search`. `join_research` waits for all four. |
| 5 | `planner` | Writes a day-by-day itinerary with a cost breakdown and a cash versus points section. |
| 6 | `validator` | Checks budget, dates, preferences, points programs, availability claims and the price caveat. |
| 7 | `refiner` | Fixes validator issues, then the plan is validated again. Capped at 2 automatic loops. |
| 8 | `human_review` | Shows the plan and asks "Is this plan adequate?" The user replies yes, or describes changes. |
| 9 | `finalize` | On approval, presents the final itinerary. Any other reply goes to `refiner` as feedback. |

## Setup

You need `uv`, `agents-cli` (`uv tool install google-agents-cli`) and the Google Cloud SDK with application default credentials.

```bash
agents-cli install
```

## Run

```bash
agents-cli playground
```

The playground reloads on save. Try a prompt such as "Plan 5 days in Lisbon from Washington DC in October for 2 people, budget $4,000." Leave out the dates to see the agent ask for them.

## Test and evaluate

```bash
uv run pytest tests/unit tests/integration   # unit and integration tests
agents-cli eval run                          # default dataset: tests/eval/datasets/basic-dataset.json
agents-cli lint                              # ruff, ty and codespell checks
```

Eval metrics are set in `tests/eval/eval_config.yaml`: `custom_response_quality` and `trip_flow_behavior`. See `tests/eval/datasets/README.md` for custom datasets and split runs.

## Playground screenshots

See `../screenshots/` for the human review prompt, the itinerary output, the hotel agent state, the destination research output and request routing.

## Project layout

- `app/agent.py`: workflow graph and all agents.
- `app/fast_api_app.py`: FastAPI server for deployment.
- `tests/`: unit, integration and eval files.
- `AGENTS.md`: development notes.

## Deploy

```bash
gcloud config set project <your-project-id>
agents-cli deploy
```

To add CI/CD and Terraform, run `agents-cli scaffold enhance`. The server also exposes the A2A protocol, so you can test it with the [A2A Inspector](https://github.com/a2aproject/a2a-inspector).
