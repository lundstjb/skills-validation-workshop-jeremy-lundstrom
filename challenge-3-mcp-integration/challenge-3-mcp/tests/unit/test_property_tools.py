import pytest

from app.mcp_server.server import (
    get_property_location,
    list_properties,
    resolve_property,
)


def test_list_properties_returns_three_with_capacity_and_pet_policy() -> None:
    props = {p["property"]: p for p in list_properties()}
    assert len(props) == 3
    assert props["sequoyah-hills-house"]["sleeps"] == 7
    assert props["sequoyah-hills-house"]["dogs_allowed"] is True
    assert props["market-square-loft"]["dogs_allowed"] is False


@pytest.mark.parametrize(
    "name, expected",
    [
        ("Market Square Loft", "market-square-loft"),
        ("market-square-loft", "market-square-loft"),
        (" FORT SANDERS FLAT ", "fort-sanders-flat"),
    ],
)
def test_resolve_property_accepts_name_variants(name: str, expected: str) -> None:
    assert resolve_property(name) == expected


def test_resolve_property_unknown_lists_valid_names() -> None:
    with pytest.raises(ValueError, match="sequoyah-hills-house"):
        resolve_property("Beach Condo")


def test_get_property_location_returns_address_and_coordinates() -> None:
    loc = get_property_location("Market Square Loft")
    assert "Market Square" in loc["address"]
    assert isinstance(loc["lat"], float)
    assert isinstance(loc["lng"], float)
