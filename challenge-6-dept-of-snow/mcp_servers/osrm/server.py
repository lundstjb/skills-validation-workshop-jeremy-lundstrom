"""OSRM MCP server, streamable HTTP. Wraps the public OSRM demo server.

Run locally: ``uv run python -m mcp_servers.osrm.server`` (port from ``PORT``,
default 8082). The demo server has no SLA and is not for production use.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from mcp_servers.osrm.client import add_eta, fetch_route

mcp = FastMCP(
    "osrm-routing",
    host="0.0.0.0",  # noqa: S104 - Cloud Run requires binding all interfaces
    port=int(os.environ.get("PORT", "8082")),
    stateless_http=True,
)


@mcp.tool()
async def route(from_lat: float, from_lng: float, to_lat: float, to_lng: float) -> dict:
    """Get the driving distance and time between two points.

    Returns distance in miles and duration in minutes. Times are free-flow and
    do not account for snow. If no route is found, returns a route_unavailable
    error and the caller must not estimate.
    """
    return await fetch_route(from_lat, from_lng, to_lat, to_lng)


@mcp.tool()
async def eta(from_lat: float, from_lng: float, to_lat: float, to_lng: float) -> dict:
    """Get the arrival time for a trip that departs now.

    Same inputs and caveats as route, plus depart_at and arrive_at in UTC.
    """
    return add_eta(await fetch_route(from_lat, from_lng, to_lat, to_lng))


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
