import pytest

from app.mcp_server.server import quote_stay


def test_house_three_nights_two_dogs() -> None:
    q = quote_stay("sequoyah-hills-house", "2027-11-01", "2027-11-04", 6, 2)
    assert q["nightly_total"] == 855
    assert q["cleaning_fee"] == 140
    assert q["pet_fee"] == 75
    assert q["estimated_total"] == 1070
    assert q["refundable_damage_deposit"] == 250


def test_loft_two_nights_no_dogs_has_no_pet_fee() -> None:
    q = quote_stay("market-square-loft", "2027-11-01", "2027-11-03", 2)
    assert q["estimated_total"] == 425
    assert q["pet_fee"] == 0


@pytest.mark.parametrize("dogs", [1, 2])
def test_pet_fee_is_flat_for_one_or_two_dogs(dogs: int) -> None:
    q = quote_stay("sequoyah-hills-house", "2027-11-01", "2027-11-04", 4, dogs)
    assert q["pet_fee"] == 75


def test_over_capacity_raises() -> None:
    with pytest.raises(ValueError, match="4"):
        quote_stay("market-square-loft", "2027-11-01", "2027-11-03", 5)


def test_zero_guests_raises() -> None:
    with pytest.raises(ValueError):
        quote_stay("market-square-loft", "2027-11-01", "2027-11-03", 0)


def test_dogs_at_no_pet_property_raises() -> None:
    with pytest.raises(ValueError):
        quote_stay("fort-sanders-flat", "2027-11-01", "2027-11-03", 2, 1)


def test_more_than_two_dogs_raises() -> None:
    with pytest.raises(ValueError, match="2"):
        quote_stay("sequoyah-hills-house", "2027-11-01", "2027-11-04", 4, 3)
