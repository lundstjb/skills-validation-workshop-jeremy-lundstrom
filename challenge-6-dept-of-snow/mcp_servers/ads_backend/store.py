"""In-memory store and tool logic for the ADS backend (fictional data).

Every method returns a JSON-serializable dict and never raises for bad input or
unknown IDs. Failures use the shapes the spec lists:

- ``{"error": "not_found", "id": ..., "message": ...}``
- ``{"error": "invalid_input", "field": ..., "message": ...}``
- ``{"error": "plow_unavailable", ...}`` when a plow cannot take an order.

There is deliberately no method that publishes an alert. ``draft_alert`` writes
a record with status ``pending_operator_approval`` and nothing more.
"""

from __future__ import annotations

import copy
import json
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

DATA_FILE = Path(__file__).with_name("data.json")

PLOW_STATUSES = ("available", "dispatched", "maintenance")
CLOSURE_STATUSES = ("active", "cleared")
ALERT_STATUSES = ("published", "pending_operator_approval")
SEVERITIES = ("info", "warning", "critical")
PRIORITY_TIERS = (1, 2, 3)
DRAFT_STATUS = "pending_operator_approval"

Result = dict[str, Any]


def not_found(kind: str, item_id: str) -> Result:
    """Build a ``not_found`` result that names the missing ID."""
    return {
        "error": "not_found",
        "id": item_id,
        "message": f"No {kind} with ID '{item_id}' exists.",
    }


def invalid_input(field: str, message: str) -> Result:
    """Build an ``invalid_input`` result that names the offending field."""
    return {"error": "invalid_input", "field": field, "message": message}


def _now() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _check_choice(field: str, value: str, allowed: tuple[str, ...]) -> Result | None:
    """Return an ``invalid_input`` result when a non-empty value is not allowed."""
    if value and value not in allowed:
        return invalid_input(
            field, f"'{value}' is not valid. Use one of: {', '.join(allowed)}."
        )
    return None


class AdsStore:
    """Synthetic ADS data with the seven backend tools as methods."""

    def __init__(self, data: dict[str, Any]) -> None:
        """Create a store from a data dict (deep-copied)."""
        self._data = copy.deepcopy(data)
        self._lock = threading.Lock()

    @classmethod
    def from_file(cls, path: Path = DATA_FILE) -> AdsStore:
        """Load the store from a JSON file."""
        return cls(json.loads(Path(path).read_text()))

    # -- plows and dispatch -------------------------------------------------

    def _plow_view(self, plow: dict[str, Any]) -> dict[str, Any]:
        """Return a plow record joined with its driver, if any."""
        view = dict(plow)
        driver = next(
            (d for d in self._data["drivers"] if d["driver_id"] == plow["driver_id"]),
            None,
        )
        view["driver"] = driver
        return view

    def list_plows(self, status: str = "", region: str = "") -> Result:
        """List plows, optionally filtered by status and region."""
        bad = _check_choice("status", status, PLOW_STATUSES)
        if bad:
            return bad
        regions = {r["region"] for r in self._data["roads"].values()}
        bad = _check_choice("region", region, tuple(sorted(regions)))
        if bad:
            return bad
        plows = [
            self._plow_view(p)
            for p in self._data["plows"]
            if (not status or p["status"] == status)
            and (not region or p["region"] == region)
        ]
        return {"count": len(plows), "plows": plows}

    def get_plow(self, plow_id: str) -> Result:
        """Return one plow with its driver and any dispatch orders."""
        plow = next((p for p in self._data["plows"] if p["plow_id"] == plow_id), None)
        if plow is None:
            return not_found("plow", plow_id)
        orders = [o for o in self._data["dispatch_orders"] if o["plow_id"] == plow_id]
        return {"plow": self._plow_view(plow), "dispatch_orders": orders}

    def create_dispatch_order(
        self,
        plow_id: str,
        road_id: str,
        priority_tier: int,
        lat: float,
        lng: float,
        notes: str = "",
    ) -> Result:
        """Assign an available plow to a location and record the order."""
        if priority_tier not in PRIORITY_TIERS:
            return invalid_input("priority_tier", "Use 1, 2 or 3.")
        if not (-90 <= lat <= 90):
            return invalid_input("lat", "Latitude must be between -90 and 90.")
        if not (-180 <= lng <= 180):
            return invalid_input("lng", "Longitude must be between -180 and 180.")
        with self._lock:
            plow = next(
                (p for p in self._data["plows"] if p["plow_id"] == plow_id), None
            )
            if plow is None:
                return not_found("plow", plow_id)
            if road_id not in self._data["roads"]:
                return not_found("road", road_id)
            if plow["status"] != "available":
                return {
                    "error": "plow_unavailable",
                    "id": plow_id,
                    "message": (
                        f"Plow {plow_id} is '{plow['status']}' and cannot take a "
                        "new dispatch order."
                    ),
                }
            order_id = f"ORD-{5001 + len(self._data['dispatch_orders'])}"
            order = {
                "order_id": order_id,
                "plow_id": plow_id,
                "road_id": road_id,
                "lat": lat,
                "lng": lng,
                "priority_tier": priority_tier,
                "status": "assigned",
                "notes": notes,
                "created_at": _now(),
            }
            self._data["dispatch_orders"].append(order)
            plow["status"] = "dispatched"
        return {"order": order}

    # -- roads --------------------------------------------------------------

    def list_closures(self, road_id: str = "", status: str = "active") -> Result:
        """List closures, by default only active ones."""
        bad = _check_choice("status", status, CLOSURE_STATUSES)
        if bad:
            return bad
        if road_id and road_id not in self._data["roads"]:
            return not_found("road", road_id)
        closures = [
            c
            for c in self._data["closures"]
            if (not road_id or c["road_id"] == road_id)
            and (not status or c["status"] == status)
        ]
        return {"count": len(closures), "closures": closures}

    def get_road_condition(
        self, road_id: str, mile_marker: float | None = None
    ) -> Result:
        """Return a road's condition, and an approximate point for a mile marker.

        The point is a straight-line interpolation between the road's endpoints
        and is only a rough position for routing.
        """
        road = self._data["roads"].get(road_id)
        if road is None:
            return not_found("road", road_id)
        condition = self._data["road_conditions"][road_id]
        result: Result = {
            "road_id": road_id,
            "name": road["name"],
            "length_miles": road["length_miles"],
            "condition": condition,
            "active_closures": [
                {
                    "closure_id": c["closure_id"],
                    "from_mile": c["from_mile"],
                    "to_mile": c["to_mile"],
                    "reason": c["reason"],
                }
                for c in self._data["closures"]
                if c["road_id"] == road_id and c["status"] == "active"
            ],
        }
        if mile_marker is not None:
            if not (0 <= mile_marker <= road["length_miles"]):
                return invalid_input(
                    "mile_marker",
                    f"{road['name']} runs from mile 0 to mile "
                    f"{road['length_miles']}.",
                )
            frac = mile_marker / road["length_miles"]
            start, end = road["start"], road["end"]
            result["location"] = {
                "mile_marker": mile_marker,
                "lat": round(start["lat"] + frac * (end["lat"] - start["lat"]), 5),
                "lng": round(start["lng"] + frac * (end["lng"] - start["lng"]), 5),
                "note": f"Approximate. Mile 0 is {start['label']}.",
            }
        return result

    # -- alerts -------------------------------------------------------------

    def list_alerts(self, status: str = "") -> Result:
        """List public alerts and drafts, optionally filtered by status."""
        bad = _check_choice("status", status, ALERT_STATUSES)
        if bad:
            return bad
        alerts = [a for a in self._data["alerts"] if not status or a["status"] == status]
        return {"count": len(alerts), "alerts": alerts}

    def draft_alert(
        self, title: str, body: str, severity: str = "info", road_id: str = ""
    ) -> Result:
        """Save a draft alert that waits for operator approval.

        The record is always written with status ``pending_operator_approval``.
        No tool in this system publishes it.
        """
        if not title.strip():
            return invalid_input("title", "Title is required.")
        if not body.strip():
            return invalid_input("body", "Body is required.")
        bad = _check_choice("severity", severity, SEVERITIES)
        if bad:
            return bad
        with self._lock:
            if road_id and road_id not in self._data["roads"]:
                return not_found("road", road_id)
            alert = {
                "alert_id": f"ALT-{9001 + len(self._data['alerts'])}",
                "title": title.strip(),
                "body": body.strip(),
                "road_id": road_id or None,
                "severity": severity or "info",
                "status": DRAFT_STATUS,
                "created_at": _now(),
            }
            self._data["alerts"].append(alert)
        return {
            "alert": alert,
            "message": "Draft saved. It is not published and awaits operator approval.",
        }
