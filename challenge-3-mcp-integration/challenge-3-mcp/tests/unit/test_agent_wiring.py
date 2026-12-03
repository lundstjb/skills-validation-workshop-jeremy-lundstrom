from pathlib import Path

import yaml
from google.adk.tools import AgentTool
from google.adk.tools.mcp_tool import McpToolset

from app.agent import maps_agent, property_agent, root_agent

PROJECT_ROOT = Path(__file__).resolve().parents[2]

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


def _toolset(agent) -> McpToolset:
    toolsets = [t for t in agent.tools if isinstance(t, McpToolset)]
    assert len(toolsets) == 1
    return toolsets[0]


def test_root_agent_name_and_tools() -> None:
    assert root_agent.name == "old_city_stays_concierge"
    assert all(isinstance(t, AgentTool) for t in root_agent.tools)
    assert [t.agent for t in root_agent.tools] == [property_agent, maps_agent]


def test_property_toolset_filters_to_the_six_custom_tools() -> None:
    assert list(_toolset(property_agent).tool_filter) == PROPERTY_TOOLS


def test_maps_toolset_filters_to_maps_tools() -> None:
    assert list(_toolset(maps_agent).tool_filter) == MAPS_TOOLS


def test_agent_name_matches_manifest() -> None:
    manifest = yaml.safe_load((PROJECT_ROOT / "agents-cli-manifest.yaml").read_text())
    assert manifest["create_params"]["root_agent_name"] == root_agent.name
