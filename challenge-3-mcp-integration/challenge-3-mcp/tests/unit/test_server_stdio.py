import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent

PROJECT_ROOT = Path(__file__).resolve().parents[2]
EXPECTED_TOOLS = {
    "list_properties",
    "check_availability",
    "quote_stay",
    "get_cancellation_refund",
    "get_property_location",
    "recommend_properties",
}


def _params() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server.server"],
        cwd=str(PROJECT_ROOT),
    )


@pytest.mark.asyncio
async def test_stdio_server_lists_exactly_six_tools() -> None:
    async with stdio_client(_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
    assert {t.name for t in tools.tools} == EXPECTED_TOOLS


@pytest.mark.asyncio
async def test_stdio_server_answers_a_tool_call() -> None:
    async with stdio_client(_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(
                "get_property_location", {"property": "fort-sanders-flat"}
            )
    text = " ".join(c.text for c in result.content if isinstance(c, TextContent))
    assert "Laurel Avenue" in text
