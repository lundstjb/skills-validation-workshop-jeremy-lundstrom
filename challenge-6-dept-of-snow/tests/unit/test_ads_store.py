"""Unit tests for the ADS backend store (fictional data)."""

from mcp_servers.ads_backend.store import DRAFT_STATUS, AdsStore


def make_store() -> AdsStore:
    """Fresh store so tests do not share state."""
    return AdsStore.from_file()


def test_list_plows_filters_by_status_and_region() -> None:
    result = make_store().list_plows(status="available", region="anchorage")
    assert result["count"] == 2
    assert all(p["status"] == "available" for p in result["plows"])
    assert result["plows"][0]["driver"]["name"]


def test_list_plows_rejects_unknown_status() -> None:
    result = make_store().list_plows(status="flying")
    assert result["error"] == "invalid_input"
    assert result["field"] == "status"


def test_get_plow_not_found_names_the_id() -> None:
    result = make_store().get_plow("PLW-999")
    assert result["error"] == "not_found"
    assert "PLW-999" in result["message"]


def test_dispatch_marks_plow_dispatched() -> None:
    store = make_store()
    result = store.create_dispatch_order("PLW-101", "seward-highway", 1, 61.07, -149.85)
    assert result["order"]["status"] == "assigned"
    assert store.get_plow("PLW-101")["plow"]["status"] == "dispatched"


def test_dispatch_rejects_unavailable_plow() -> None:
    result = make_store().create_dispatch_order(
        "PLW-104", "seward-highway", 1, 61.07, -149.85
    )
    assert result["error"] == "plow_unavailable"


def test_dispatch_validates_inputs() -> None:
    store = make_store()
    assert store.create_dispatch_order("PLW-101", "seward-highway", 9, 61, -149)[
        "field"
    ] == "priority_tier"
    assert store.create_dispatch_order("PLW-101", "seward-highway", 1, 99, -149)[
        "field"
    ] == "lat"
    assert store.create_dispatch_order("PLW-101", "no-road", 1, 61, -149)["error"] == (
        "not_found"
    )


def test_list_closures_defaults_to_active() -> None:
    result = make_store().list_closures()
    assert result["count"] == 3
    assert all(c["status"] == "active" for c in result["closures"])
    both = make_store().list_closures(status="")
    assert both["count"] == 4


def test_road_condition_with_mile_marker_interpolates() -> None:
    result = make_store().get_road_condition("seward-highway", 12)
    assert result["condition"]["status"] == "restricted"
    assert 61.0 < result["location"]["lat"] < 61.2
    closure = result["active_closures"][0]
    assert (closure["closure_id"], closure["from_mile"], closure["to_mile"]) == (
        "CL-2002",
        105,
        110,
    )


def test_road_condition_rejects_out_of_range_mile() -> None:
    result = make_store().get_road_condition("seward-highway", 500)
    assert result["error"] == "invalid_input"
    assert result["field"] == "mile_marker"
    assert make_store().get_road_condition("nope")["error"] == "not_found"


def test_draft_alert_is_never_published() -> None:
    store = make_store()
    result = store.draft_alert(
        "Parks Highway closed", "Closed for visibility.", "warning", "parks-highway"
    )
    assert result["alert"]["status"] == DRAFT_STATUS
    assert "awaits operator approval" in result["message"]
    drafts = store.list_alerts(status=DRAFT_STATUS)["alerts"]
    assert result["alert"]["alert_id"] in {a["alert_id"] for a in drafts}


def test_draft_alert_validation() -> None:
    store = make_store()
    assert store.draft_alert("", "body")["field"] == "title"
    assert store.draft_alert("t", "b", severity="loud")["field"] == "severity"
    assert store.draft_alert("t", "b", road_id="nope")["error"] == "not_found"


def test_no_publish_capability_exists() -> None:
    """Safety rule 1: the store and the server expose no publish tool."""
    from mcp_servers.ads_backend import server

    assert not [n for n in dir(AdsStore) if "publish" in n.lower()]
    tool_names = {t for t in dir(server) if "publish" in t.lower()}
    assert tool_names == set()
