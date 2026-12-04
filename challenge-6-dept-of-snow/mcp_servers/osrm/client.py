"""Thin client and result shaping for the public OSRM demo server.

The demo server has no SLA, so failure is expected. Every function returns a
dict. Failures use ``{"error": "route_unavailable", ...}`` or
``{"error": "invalid_input", ...}`` and never raise.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httpx

OSRM_BASE_URL = "https://router.project-osrm.org"
METERS_PER_MILE = 1609.344
TIMEOUT_SECONDS = 10.0

Result = dict[str, Any]


def route_unavailable(message: str) -> Result:
    """Build a ``route_unavailable`` result."""
    return {"error": "route_unavailable", "message": message}


def validate_point(name: str, lat: float, lng: float) -> Result | None:
    """Return an ``invalid_input`` result if a coordinate pair is out of range."""
    if not (-90 <= lat <= 90):
        return {
            "error": "invalid_input",
            "field": f"{name}_lat",
            "message": "Latitude must be between -90 and 90.",
        }
    if not (-180 <= lng <= 180):
        return {
            "error": "invalid_input",
            "field": f"{name}_lng",
            "message": "Longitude must be between -180 and 180.",
        }
    return None


def shape_route(payload: dict[str, Any]) -> Result:
    """Turn an OSRM route payload into a compact result.

    Returns ``route_unavailable`` when OSRM found no route.
    """
    if payload.get("code") != "Ok" or not payload.get("routes"):
        return route_unavailable(
            f"OSRM found no route (code: {payload.get('code', 'unknown')})."
        )
    best = payload["routes"][0]
    return {
        "distance_miles": round(best["distance"] / METERS_PER_MILE, 1),
        "duration_minutes": round(best["duration"] / 60),
        "source": "OSRM demo server, free-flow driving time with no snow adjustment.",
    }


async def fetch_route(
    from_lat: float,
    from_lng: float,
    to_lat: float,
    to_lng: float,
    client: httpx.AsyncClient | None = None,
    base_url: str = OSRM_BASE_URL,
) -> Result:
    """Ask OSRM for the driving route between two points."""
    for name, lat, lng in (("from", from_lat, from_lng), ("to", to_lat, to_lng)):
        bad = validate_point(name, lat, lng)
        if bad:
            return bad
    url = (
        f"{base_url}/route/v1/driving/{from_lng},{from_lat};{to_lng},{to_lat}"
        "?overview=false"
    )
    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=TIMEOUT_SECONDS)
    try:
        response = await http.get(url)
        response.raise_for_status()
        return shape_route(response.json())
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        return route_unavailable(f"OSRM could not be reached or answered badly: {exc}")
    finally:
        if owns_client:
            await http.aclose()


def add_eta(route: Result, now: datetime | None = None) -> Result:
    """Add an arrival time to a successful route result. Errors pass through."""
    if "error" in route:
        return route
    start = now or datetime.now(UTC)
    arrival = start + timedelta(minutes=route["duration_minutes"])
    return {
        **route,
        "depart_at": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "arrive_at": arrival.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
