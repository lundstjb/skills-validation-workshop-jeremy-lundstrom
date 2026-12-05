# Old City Stays Concierge (Challenge 3: MCP Integration)

A multi-agent guest concierge built with Google ADK for "Old City Stays", a fictional host of three short-term rentals in Knoxville, Tennessee. A root agent routes each question to one or both of two sub-agents, and each sub-agent gets its tools from an MCP server:

- `property_agent` uses a custom MCP server written in Python with six read-only tools over seeded host data.
- `maps_agent` uses Google's hosted Maps MCP server (Maps Experience agent tools, formerly Maps Grounding Lite) for places, routes and weather.

Every answer ends with a `Sources:` line.

## Architecture

- `app/mcp_server/data.py`: seeded properties, rates, booked dates and home football Saturdays. Fees, capacities, pet rules and cancellation tiers match the challenge 2 corpus.
- `app/mcp_server/server.py`: a FastMCP server with six tools. The agent launches it as a local process.
- `app/agent.py`: `property_agent`, `maps_agent` and the root `old_city_stays_concierge`. Each agent has its own `McpToolset` with a `tool_filter`, so it only sees its own tools.
- The sub-agents are wrapped as `AgentTool`s on the root, so one question can call both and produce one combined answer.

Custom tools (all read-only, nothing books or changes anything):

| Tool | Purpose |
| --- | --- |
| `list_properties` | The three properties with capacity and pet policy. |
| `check_availability` | Open or booked, with conflicting dates. Home football weekends need both the Friday and Saturday night. |
| `quote_stay` | Itemized estimate: nightly total, cleaning fee, pet fee and refundable damage deposit. |
| `get_cancellation_refund` | Refund by days before check-in (7 or more, 3 to 6, under 3). |
| `get_property_location` | Address and coordinates, handed to the Maps agent for nearby searches. |
| `recommend_properties` | Properties that fit the party, dogs and dates, best fit first, with a reason for each exclusion. |

Dates are `YYYY-MM-DD`. Check-in is inclusive and check-out is exclusive, so a stay can start the day another booking ends.

## Setup

Requires Python 3.12, `uv`, `agents-cli` 1.17 or later, and `gcloud` application default credentials.

```bash
agents-cli install
cp .env.example .env   # set GOOGLE_CLOUD_PROJECT and GOOGLE_MAPS_API_KEY
```

The Maps key comes from a Google Cloud project with the Maps Experience agent tools API (`mapstools.googleapis.com`) enabled on both the project and the key. The agent reads it only from the `GOOGLE_MAPS_API_KEY` environment variable. `.env` is gitignored.

## Run and test

```bash
uv run pytest tests/unit -q   # unit tests, no model or network calls
agents-cli lint
agents-cli playground         # chat UI at the address the CLI prints
```

## Playground prompts

One prompt per area. Expected behavior in parentheses.

1. "Which of your properties allow dogs, and how many people does each sleep?" (`list_properties`)
2. "Is the Sequoyah Hills House free Oct 8 to Oct 11, 2027?" (booked, `check_availability` reports the conflict)
3. "Can I book the Fort Sanders Flat for just Saturday night, Sept 4, 2027?" (rejected by the football weekend minimum)
4. "Quote the Sequoyah Hills House for 6 of us and 2 dogs, Nov 1 to Nov 4, 2027." (`quote_stay`: 1070 total plus a 250 deposit)
5. "If I cancel 5 days before an Oct 10, 2027 check-in on a 855 dollar stay with a 140 dollar cleaning fee, what do I get back?" (`get_cancellation_refund`: 567.50)
6. "We are 6 people with a dog, Nov 1 to Nov 4, 2027. Which property fits?" (`recommend_properties`: the Sequoyah Hills House)
7. "Find coffee shops within walking distance of the Market Square Loft." (cross-server: location from the custom server, then Maps)
8. "Can you write me a poem about databases?" (declined, `Sources: none`)

## Playground screenshots

See `../screenshots/` for one screenshot per prompt above. Prompt 7 (the cross-server question) has no Playground image because model quota limits blocked it. Its evidence is the `agents-cli run` output, captured as an image in `../screenshots/07-cross-server-coffee-cli-output.png` and as text in `../screenshots/07-cross-server-coffee-cli-output.txt`. It shows the root agent calling `property_agent` (custom MCP server) for the property location, then `maps_agent` (Google Maps MCP server) for nearby coffee shops.
