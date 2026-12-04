"""Unit tests for the OSRM client. No network: httpx is mocked."""

import asyncio
from datetime import UTC, datetime

import httpx

from mcp_servers.osrm.client import add_eta, fetch_route, shape_route

OK_PAYLOAD = {"code": "Ok", "routes": [{"distance": 16093.44, "duration": 1260}]}


def run_route(handler, **kwargs):
    """Call fetch_route against a mocked OSRM."""

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            return await fetch_route(61.2, -149.9, 61.0, -149.8, client=c, **kwargs)

    return asyncio.run(go())


def test_shape_route_converts_units() -> None:
    result = shape_route(OK_PAYLOAD)
    assert result["distance_miles"] == 10.0
    assert result["duration_minutes"] == 21


def test_fetch_route_success() -> None:
    result = run_route(lambda req: httpx.Response(200, json=OK_PAYLOAD))
    assert result["distance_miles"] == 10.0


def test_fetch_route_no_route_is_route_unavailable() -> None:
    result = run_route(lambda req: httpx.Response(200, json={"code": "NoRoute"}))
    assert result["error"] == "route_unavailable"


def test_fetch_route_unreachable_is_route_unavailable() -> None:
    def boom(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    assert run_route(boom)["error"] == "route_unavailable"


def test_fetch_route_http_error_is_route_unavailable() -> None:
    assert run_route(lambda req: httpx.Response(503))["error"] == "route_unavailable"


def test_fetch_route_rejects_bad_coordinates() -> None:
    result = asyncio.run(fetch_route(100, -149.9, 61.0, -149.8))
    assert result["error"] == "invalid_input"
    assert result["field"] == "from_lat"


def test_add_eta_and_error_passthrough() -> None:
    now = datetime(2026, 12, 4, 12, 0, tzinfo=UTC)
    result = add_eta(shape_route(OK_PAYLOAD), now=now)
    assert result["arrive_at"] == "2026-12-04T12:21:00Z"
    err = {"error": "route_unavailable", "message": "x"}
    assert add_eta(err) == err
