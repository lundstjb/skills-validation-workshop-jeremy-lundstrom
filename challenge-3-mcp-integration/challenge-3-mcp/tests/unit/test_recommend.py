from app.mcp_server.server import recommend_properties


def test_six_guests_one_dog_recommends_only_the_house() -> None:
    r = recommend_properties(6, 1, "2027-11-01", "2027-11-04")
    assert len(r["matches"]) == 1
    assert r["matches"][0]["property"] == "sequoyah-hills-house"
    excluded = {e["property"] for e in r["excluded"]}
    assert excluded == {"market-square-loft", "fort-sanders-flat"}


def test_two_guests_ranks_smallest_fit_first() -> None:
    r = recommend_properties(2, 0, "2027-11-01", "2027-11-03")
    assert [m["property"] for m in r["matches"]] == [
        "market-square-loft",
        "fort-sanders-flat",
        "sequoyah-hills-house",
    ]


def test_booked_property_is_excluded_with_reason() -> None:
    r = recommend_properties(2, 0, "2027-09-25", "2027-09-26")
    loft = next(e for e in r["excluded"] if e["property"] == "market-square-loft")
    assert "booking" in loft["reason"] or "2027-09-24 to 2027-09-27" in loft["reason"]


def test_nothing_fits_returns_empty_matches_not_error() -> None:
    r = recommend_properties(8, 0, "2027-11-01", "2027-11-03")
    assert r["matches"] == []
    assert len(r["excluded"]) == 3
