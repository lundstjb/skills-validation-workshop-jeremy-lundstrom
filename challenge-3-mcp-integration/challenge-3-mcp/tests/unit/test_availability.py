import pytest

from app.mcp_server.server import check_availability

LOFT = "market-square-loft"


def test_open_dates_are_available() -> None:
    r = check_availability(LOFT, "2027-11-01", "2027-11-03")
    assert r["available"] is True
    assert r["nights"] == 2


def test_overlapping_booking_is_unavailable_and_lists_conflict() -> None:
    r = check_availability(LOFT, "2027-09-25", "2027-09-26")
    assert r["available"] is False
    assert r["conflicts"] == ["2027-09-24 to 2027-09-27"]


def test_back_to_back_stay_is_available() -> None:
    assert check_availability(LOFT, "2027-09-27", "2027-09-29")["available"] is True


def test_checkout_before_checkin_raises() -> None:
    with pytest.raises(ValueError):
        check_availability(LOFT, "2027-11-03", "2027-11-01")


def test_malformed_date_raises() -> None:
    with pytest.raises(ValueError):
        check_availability(LOFT, "11/01/2027", "2027-11-03")


def test_football_saturday_only_is_rejected() -> None:
    r = check_availability(LOFT, "2027-09-04", "2027-09-05")
    assert r["available"] is False
    assert any("two-night minimum" in reason for reason in r["reasons"])


def test_football_friday_only_is_rejected() -> None:
    assert check_availability(LOFT, "2027-09-03", "2027-09-04")["available"] is False


def test_football_friday_and_saturday_is_accepted() -> None:
    assert check_availability(LOFT, "2027-09-03", "2027-09-05")["available"] is True


def test_sunday_night_after_football_weekend_is_unaffected() -> None:
    assert check_availability(LOFT, "2027-09-05", "2027-09-06")["available"] is True
