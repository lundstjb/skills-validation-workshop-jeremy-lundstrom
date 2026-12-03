# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import (
    McpToolset,
    StdioConnectionParams,
    StreamableHTTPConnectionParams,
)
from google.genai import types
from mcp import StdioServerParameters

load_dotenv()

MODEL = "gemini-3.8-flash"
HOST_CONTACT = "the guest line at 865-555-0142 (daily, 8 AM to 9 PM Eastern)"
PROJECT_ROOT = Path(__file__).resolve().parent.parent

PROPERTY_TOOLS = [
    "list_properties",
    "check_availability",
    "quote_stay",
    "get_cancellation_refund",
    "get_property_location",
    "recommend_properties",
]
MAPS_TOOLS = [
    "search_places",
    "lookup_weather",
    "compute_routes",
    "search_along_route",
    "resolve_names",
    "resolve_maps_urls",
]


def _model() -> Gemini:
    """Build the Gemini model with retries."""
    return Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))


property_agent = Agent(
    name="property_agent",
    model=_model(),
    description=(
        "Old City Stays host data: the three properties, availability, stay "
        "quotes, cancellation refunds, addresses and property recommendations."
    ),
    instruction="""You answer questions about Old City Stays properties using your tools.

Call a tool for every question. Report only what the tools return. Quote amounts
and dates exactly as returned. Name the tool you used for each fact so the caller
can cite it. If a tool raises an error, relay its message. Never invent rates,
availability, fees or policies. Quotes are estimates, not bookings.""",
    tools=[
        McpToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=sys.executable,
                    args=["-m", "app.mcp_server.server"],
                    cwd=str(PROJECT_ROOT),
                ),
                timeout=10,
            ),
            tool_filter=PROPERTY_TOOLS,
        )
    ],
)

maps_agent = Agent(
    name="maps_agent",
    model=_model(),
    description=(
        "Places, distances, routes and weather in and around Knoxville, "
        "from Google Maps."
    ),
    instruction="""You answer questions about places, distances, routes and weather using Google Maps tools.

Use the Maps tools for every question. Report only what they return, with place
names. End with "Google Maps" as the source. If a tool fails, say so and do not
guess.""",
    tools=[
        McpToolset(
            connection_params=StreamableHTTPConnectionParams(
                url="https://mapstools.googleapis.com/mcp",
                headers={
                    "X-Goog-Api-Key": os.getenv("GOOGLE_MAPS_API_KEY", ""),
                    "Content-Type": "application/json",
                    "Accept": "application/json, text/event-stream",
                },
                timeout=5,
                sse_read_timeout=300,
            ),
            tool_filter=MAPS_TOOLS,
        )
    ],
)

ROOT_INSTRUCTION = f"""You are the guest concierge for Old City Stays, a host of three short-term
rentals in Knoxville, Tennessee: the Market Square Loft, the Sequoyah Hills House
and the Fort Sanders Flat. You answer guest questions about the stays and about
Knoxville for their trip. You have two tools. Always base answers on tool
results, never on memory.

Tools:
- property_agent: host facts (property details, rates, availability, quotes,
  cancellation refunds, recommendations, addresses).
- maps_agent: places, distances, routes and weather near the stays.

Routing:
1. Host facts go to property_agent.
2. Places, distances, routes and weather go to maps_agent.
3. A nearby-places question about a named property calls property_agent for the
   property's location first, then maps_agent with that address.
4. A question that needs both calls both tools. Combine the results in one answer.
5. Policy questions that no tool covers (for example pet weight limits) get no
   guess. Say you do not have that information and point the guest to
   {HOST_CONTACT}.
6. Questions unrelated to the stays, Knoxville or the guest's trip get one short,
   polite sentence declining, and an offer to help with the stay or the trip.
7. You take no actions. You cannot book, change or cancel a reservation. Label
   every price as an estimate.

Answer format: a concise, plain-language reply, then a final line starting with
"Sources:" naming the tool or tools used (for example "Sources: check_availability,
quote_stay" or "Sources: get_property_location, Google Maps"). If you decline or
say you do not have the information, end with "Sources: none".
Never put a fact in the answer that is not in a tool result."""

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml:
    # telemetry reports this name as gen_ai.agent.name, and agents-cli reports the
    # manifest's value. Renaming the agent only here makes the two disagree, and
    # anything selecting traces by name stops finding this agent's.
    name="old_city_stays_concierge",
    model=_model(),
    instruction=ROOT_INSTRUCTION,
    tools=[AgentTool(agent=property_agent), AgentTool(agent=maps_agent)],
)

app = App(
    root_agent=root_agent,
    name="app",
)
