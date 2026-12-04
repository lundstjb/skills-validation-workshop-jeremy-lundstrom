"""ADS backend MCP server (fictional data), streamable HTTP.

Run locally: ``uv run python -m mcp_servers.ads_backend.server`` (port from
``PORT``, default 8081). On Cloud Run the service is IAM-authenticated, so
callers send a Google ID token. The data lives in memory and resets when the
instance restarts, so deploy with a single instance.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from mcp_servers.ads_backend.store import AdsStore

STORE = AdsStore.from_file()

mcp = FastMCP(
    "ads-backend",
    host="0.0.0.0",  # noqa: S104 - Cloud Run requires binding all interfaces
    port=int(os.environ.get("PORT", "8081")),
    stateless_http=True,
)


@mcp.tool()
def list_plows(status: str = "", region: str = "") -> dict:
    """List ADS plows with driver and position.

    Args:
        status: Optional filter: available, dispatched or maintenance.
        region: Optional filter: anchorage, mat-su, kenai or valdez.
    """
    return STORE.list_plows(status, region)


@mcp.tool()
def get_plow(plow_id: str) -> dict:
    """Get one plow by ID (for example PLW-101) with its dispatch orders."""
    return STORE.get_plow(plow_id)


@mcp.tool()
def create_dispatch_order(
    plow_id: str,
    road_id: str,
    priority_tier: int,
    lat: float,
    lng: float,
    notes: str = "",
) -> dict:
    """Assign an available plow to a location. Marks the plow dispatched.

    Args:
        plow_id: Plow ID, for example PLW-101. The plow must be available.
        road_id: Road ID, for example seward-highway.
        priority_tier: 1, 2 or 3 (1 is highest).
        lat: Destination latitude.
        lng: Destination longitude.
        notes: Optional free text.
    """
    return STORE.create_dispatch_order(plow_id, road_id, priority_tier, lat, lng, notes)


@mcp.tool()
def list_closures(road_id: str = "", status: str = "active") -> dict:
    """List road closures. Defaults to active closures.

    Args:
        road_id: Optional road ID, for example parks-highway.
        status: active or cleared. Pass an empty string for both.
    """
    return STORE.list_closures(road_id, status)


@mcp.tool()
def get_road_condition(road_id: str, mile_marker: float | None = None) -> dict:
    """Get a road's surface, visibility, snowfall and status.

    Args:
        road_id: Road ID: seward-highway, glenn-highway, parks-highway,
            richardson-highway or sterling-highway.
        mile_marker: Optional mile marker. Adds an approximate lat/lng for routing.
    """
    return STORE.get_road_condition(road_id, mile_marker)


@mcp.tool()
def list_alerts(status: str = "") -> dict:
    """List public alerts and drafts.

    Args:
        status: Optional filter: published or pending_operator_approval.
    """
    return STORE.list_alerts(status)


@mcp.tool()
def draft_alert(
    title: str, body: str, severity: str = "info", road_id: str = ""
) -> dict:
    """Save a DRAFT public alert. It is never published by this system.

    The draft gets status pending_operator_approval. An operator must approve it
    outside this system.

    Args:
        title: Short alert title.
        body: Alert text for the public.
        severity: info, warning or critical.
        road_id: Optional road ID the alert is about.
    """
    return STORE.draft_alert(title, body, severity, road_id)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
