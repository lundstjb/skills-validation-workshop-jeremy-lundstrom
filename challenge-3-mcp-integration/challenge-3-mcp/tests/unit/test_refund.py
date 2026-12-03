import pytest

from app.mcp_server.server import get_cancellation_refund

CHECK_IN = "2027-10-10"


def test_seven_days_out_is_full_refund() -> None:
    r = get_cancellation_refund(CHECK_IN, "2027-10-03", 855, 140)
    assert r["total_refund"] == 995.0


def test_six_days_out_is_half_nightly_full_cleaning() -> None:
    r = get_cancellation_refund(CHECK_IN, "2027-10-04", 855, 140)
    assert r["nightly_refund"] == 427.5
    assert r["cleaning_refund"] == 140.0
    assert r["total_refund"] == 567.5


def test_three_days_out_is_half_tier() -> None:
    r = get_cancellation_refund(CHECK_IN, "2027-10-07", 855, 140)
    assert r["nightly_refund"] == 427.5
    assert r["cleaning_refund"] == 140.0
    assert r["total_refund"] == 567.5


def test_two_days_out_is_no_refund() -> None:
    assert (
        get_cancellation_refund(CHECK_IN, "2027-10-08", 855, 140)["total_refund"] == 0.0
    )


def test_cancel_after_check_in_is_no_refund() -> None:
    assert (
        get_cancellation_refund(CHECK_IN, "2027-10-12", 855, 140)["total_refund"] == 0.0
    )


def test_malformed_date_raises() -> None:
    with pytest.raises(ValueError):
        get_cancellation_refund(CHECK_IN, "Oct 3", 855, 140)
