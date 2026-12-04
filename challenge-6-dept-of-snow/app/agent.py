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

"""ADS (fictional Alaska Department of Snow) storm-operations agents.

A router with three specialists. The specialists read live data from two
IAM-protected MCP servers on Cloud Run, policy text from a Vertex AI RAG Engine
corpus, and current conditions from Google Search. No agent has a tool that
publishes an alert.
"""

import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool, google_search
from google.adk.tools.mcp_tool import McpToolset, StreamableHTTPConnectionParams
from google.adk.tools.retrieval.vertex_ai_rag_retrieval import VertexAiRagRetrieval
from google.genai import types

from app import instructions
from app.auth import make_header_provider

load_dotenv()

# Default model. Set ADS_MODEL to evaluate on another model, for example when the
# default is out of capacity. Deployments leave it unset.
MODEL = os.environ.get("ADS_MODEL", "gemini-3.8-flash")

ADS_MCP_URL = os.environ.get(
    "ADS_MCP_URL", "https://ads-backend-mcp-1045233886407.us-east1.run.app"
)
OSRM_MCP_URL = os.environ.get(
    "OSRM_MCP_URL", "https://osrm-mcp-1045233886407.us-east1.run.app"
)

ADS_PLOW_TOOLS = [
    "list_plows",
    "get_plow",
    "create_dispatch_order",
    "get_road_condition",
    "list_closures",
]
ADS_ROAD_TOOLS = ["list_closures", "get_road_condition"]
ADS_ALERT_TOOLS = ["list_alerts", "list_closures", "get_road_condition", "draft_alert"]
OSRM_TOOLS = ["route", "eta"]


def _model() -> Gemini:
    """Build the Gemini model with retries."""
    return Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(
            attempts=5, initial_delay=2.0, max_delay=30.0, exp_base=2.0
        ),
    )


def _mcp(base_url: str, tool_filter: list[str]) -> McpToolset:
    """Build an MCP toolset for a Cloud Run service that needs a Google ID token."""
    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=f"{base_url}/mcp", timeout=30, sse_read_timeout=300
        ),
        tool_filter=tool_filter,
        header_provider=make_header_provider(base_url),
    )


# ADK cannot mix google_search with other tools on one agent, so each of these
# is its own agent, wrapped as a tool for the specialists.
policy_search_agent = Agent(
    name="policy_search",
    model=_model(),
    description=(
        "Looks up ADS policy and procedure text: priority tiers, dispatch rules, "
        "closure and reopening thresholds, alert approval and wording rules, "
        "fuel, shifts, avalanche procedures."
    ),
    instruction=instructions.POLICY_SEARCH,
    tools=[
        VertexAiRagRetrieval(
            name="retrieve_ads_policy",
            description="Retrieve passages from the ADS policy documents.",
            rag_resources=[{"rag_corpus": os.environ["RAG_CORPUS"]}],
            similarity_top_k=5,
            vector_distance_threshold=0.42,
        )
    ],
)

google_search_agent = Agent(
    name="google_search",
    model=_model(),
    description=(
        "Searches the public web for live conditions such as weather, forecasts "
        "and current events."
    ),
    instruction=instructions.GOOGLE_SEARCH,
    tools=[google_search],
)

policy_tool = AgentTool(agent=policy_search_agent)
search_tool = AgentTool(agent=google_search_agent)

field_dispatch = Agent(
    name="field_dispatch",
    model=_model(),
    description=(
        "Plows, drivers and dispatch orders, routes and ETAs, and the dispatch, "
        "priority-tier, fuel and driver-shift rules."
    ),
    instruction=instructions.FIELD_DISPATCH,
    tools=[_mcp(ADS_MCP_URL, ADS_PLOW_TOOLS), _mcp(OSRM_MCP_URL, OSRM_TOOLS), policy_tool],
    # No transfers: each turn ends with the specialist, and the next turn
    # starts again at the router. One specialist per turn.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

road_status = Agent(
    name="road_status",
    model=_model(),
    description=(
        "Road closures and conditions, live weather, and the closure, "
        "restriction and reopening rules."
    ),
    instruction=instructions.ROAD_STATUS,
    tools=[_mcp(ADS_MCP_URL, ADS_ROAD_TOOLS), policy_tool, search_tool],
    # No transfers: each turn ends with the specialist, and the next turn
    # starts again at the router. One specialist per turn.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

public_comms = Agent(
    name="public_comms",
    model=_model(),
    description=(
        "Drafts public alerts for operator approval and explains the alert "
        "approval and wording rules. Cannot publish."
    ),
    instruction=instructions.PUBLIC_COMMS,
    tools=[_mcp(ADS_MCP_URL, ADS_ALERT_TOOLS), policy_tool, search_tool],
    # No transfers: each turn ends with the specialist, and the next turn
    # starts again at the router. One specialist per turn.
    disallow_transfer_to_parent=True,
    disallow_transfer_to_peers=True,
)

root_agent = Agent(
    # Keep in sync with create_params.root_agent_name in agents-cli-manifest.yaml:
    # telemetry reports this name as gen_ai.agent.name, and agents-cli reports the
    # manifest's value. Renaming the agent only here makes the two disagree, and
    # anything selecting traces by name stops finding this agent's.
    name="ads_router",
    model=_model(),
    description="Routes ADS storm-operations requests to one specialist.",
    instruction=instructions.ROUTER,
    sub_agents=[field_dispatch, road_status, public_comms],
)

app = App(
    root_agent=root_agent,
    name="app",
)
