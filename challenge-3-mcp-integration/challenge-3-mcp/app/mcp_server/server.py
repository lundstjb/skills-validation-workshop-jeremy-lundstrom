"""Old City Stays property tools, served over MCP.

All tools are read-only. Nothing here books, cancels or changes anything.
"""

import re
from datetime import date, timedelta

from mcp.server.fastmcp import FastMCP

from app.mcp_server.data import (
    BOOKED,
    DAMAGE_DEPOSIT,
    FOOTBALL_SATURDAYS,
    MAX_DOGS,
    PET_FEE,
    PROPERTIES,
)


def resolve_property(name: str) -> str:
    """Return the property key for a guest-typed name, or raise ValueError."""
    key = re.sub(r"\s+", "-", name.strip().lower())
    if key not in PROPERTIES:
        valid = ", ".join(PROPERTIES)
        raise ValueError(f"Unknown property '{name}'. Valid properties: {valid}")
    return key


def list_properties() -> list[dict]:
    """List the three Old City Stays properties with capacity and pet policy."""
    return [
        {
            "property": key,
            "name": p["name"],
            "sleeps": p["sleeps"],
            "bedrooms": p["bedrooms"],
            "bathrooms": p["bathrooms"],
            "dogs_allowed": p["dogs_allowed"],
            "neighborhood": p["neighborhood"],
        }
        for key, p in PROPERTIES.items()
    ]


def get_property_location(property: str) -> dict:
    """Return the street address and coordinates of a property.

    Args:
        property: Property name, for example "Market Square Loft".
    """
    key = resolve_property(property)
    p = PROPERTIES[key]
    return {
        "property": key,
        "name": p["name"],
        "address": p["address"],
        "lat": p["lat"],
        "lng": p["lng"],
        "neighborhood": p["neighborhood"],
    }


def parse_stay(check_in: str, check_out: str) -> tuple[date, date]:
    """Parse ISO dates and validate that check-out is after check-in."""
    try:
        start = date.fromisoformat(check_in)
        end = date.fromisoformat(check_out)
    except (TypeError, ValueError):
        raise ValueError(
            f"Dates must be ISO YYYY-MM-DD strings, got '{check_in}' and '{check_out}'."
        ) from None
    if end <= start:
        raise ValueError("check_out must be after check_in.")
    return start, end


def check_availability(property: str, check_in: str, check_out: str) -> dict:
    """Check whether a property is open for a stay.

    Check-in is inclusive and check-out is exclusive, so a stay may start the
    day another booking ends. Home football weekends need both the Friday and
    Saturday nights.

    Args:
        property: Property name, for example "Market Square Loft".
        check_in: Check-in date, YYYY-MM-DD.
        check_out: Check-out date, YYYY-MM-DD.
    """
    key = resolve_property(property)
    start, end = parse_stay(check_in, check_out)

    conflicts = [
        f"{b_in} to {b_out}"
        for b_in, b_out in BOOKED.get(key, [])
        if start < date.fromisoformat(b_out) and end > date.fromisoformat(b_in)
    ]
    reasons = []
    if conflicts:
        reasons.append(
            "Those dates overlap an existing booking: " + "; ".join(conflicts) + "."
        )

    nights = {start + timedelta(days=i) for i in range((end - start).days)}
    for sat_str in FOOTBALL_SATURDAYS:
        sat = date.fromisoformat(sat_str)
        protected = {sat - timedelta(days=1), sat}
        if nights & protected and not protected <= nights:
            reasons.append(
                "Home football weekends require a two-night minimum covering "
                "Friday and Saturday nights."
            )
            break

    return {
        "property": key,
        "check_in": check_in,
        "check_out": check_out,
        "nights": (end - start).days,
        "available": not reasons,
        "conflicts": conflicts,
        "reasons": reasons,
    }


def quote_stay(
    property: str, check_in: str, check_out: str, guests: int, dogs: int = 0
) -> dict:
    """Itemized price estimate for a stay. Not a booking and no availability check.

    Args:
        property: Property name, for example "Sequoyah Hills House".
        check_in: Check-in date, YYYY-MM-DD.
        check_out: Check-out date, YYYY-MM-DD.
        guests: Number of guests.
        dogs: Number of pet dogs. Service animals are allowed everywhere at no
            fee and are not counted here.
    """
    key = resolve_property(property)
    start, end = parse_stay(check_in, check_out)
    p = PROPERTIES[key]

    if guests < 1:
        raise ValueError("guests must be at least 1.")
    if guests > p["sleeps"]:
        raise ValueError(f"{p['name']} sleeps {p['sleeps']} guests at most.")
    if dogs < 0:
        raise ValueError("dogs cannot be negative.")
    if dogs > 0 and not p["dogs_allowed"]:
        raise ValueError(f"{p['name']} does not allow pet dogs.")
    if dogs > MAX_DOGS:
        raise ValueError(f"At most {MAX_DOGS} dogs are allowed.")

    nights = (end - start).days
    nightly_total = nights * p["nightly_rate"]
    pet_fee = PET_FEE if dogs > 0 else 0
    return {
        "property": key,
        "nights": nights,
        "nightly_rate": p["nightly_rate"],
        "nightly_total": nightly_total,
        "cleaning_fee": p["cleaning_fee"],
        "pet_fee": pet_fee,
        "estimated_total": nightly_total + p["cleaning_fee"] + pet_fee,
        "refundable_damage_deposit": DAMAGE_DEPOSIT,
        "currency": "USD",
        "note": "Estimate only. This is not a booking.",
    }


def get_cancellation_refund(
    check_in: str, cancel_date: str, nightly_total: float, cleaning_fee: float
) -> dict:
    """Work out the refund for a cancellation, by calendar days before check-in.

    Seven or more days: full nightly total and cleaning fee. Three to six days:
    50% of the nightly total and the full cleaning fee. Fewer than three days:
    no refund. The damage deposit is released separately.

    Args:
        check_in: Check-in date, YYYY-MM-DD.
        cancel_date: Date the guest cancels, YYYY-MM-DD.
        nightly_total: Total of the nightly charges paid.
        cleaning_fee: Cleaning fee paid.
    """
    try:
        start = date.fromisoformat(check_in)
        cancelled = date.fromisoformat(cancel_date)
    except (TypeError, ValueError):
        raise ValueError(
            f"Dates must be ISO YYYY-MM-DD strings, got '{check_in}' and '{cancel_date}'."
        ) from None

    days = (start - cancelled).days
    if days >= 7:
        tier, nightly, cleaning = (
            "7 or more days before check-in",
            nightly_total,
            cleaning_fee,
        )
    elif days >= 3:
        tier, nightly, cleaning = (
            "3 to 6 days before check-in",
            nightly_total * 0.5,
            cleaning_fee,
        )
    else:
        tier, nightly, cleaning = "fewer than 3 days before check-in", 0.0, 0.0

    return {
        "tier": tier,
        "days_before_check_in": days,
        "nightly_refund": round(nightly, 2),
        "cleaning_refund": round(cleaning, 2),
        "total_refund": round(nightly + cleaning, 2),
        "note": "The refundable damage deposit is released separately.",
    }


def recommend_properties(guests: int, dogs: int, check_in: str, check_out: str) -> dict:
    """Recommend properties that fit a party and dates, best fit first.

    Matches are ranked by fewest spare beds, then lower estimated total.
    Properties that do not fit are listed in `excluded` with a reason.

    Args:
        guests: Number of guests.
        dogs: Number of pet dogs.
        check_in: Check-in date, YYYY-MM-DD.
        check_out: Check-out date, YYYY-MM-DD.
    """
    parse_stay(check_in, check_out)
    matches: list[dict] = []
    excluded: list[dict] = []
    for key, p in PROPERTIES.items():
        try:
            quote = quote_stay(key, check_in, check_out, guests, dogs)
        except ValueError as exc:
            excluded.append({"property": key, "reason": str(exc)})
            continue
        avail = check_availability(key, check_in, check_out)
        if not avail["available"]:
            excluded.append({"property": key, "reason": " ".join(avail["reasons"])})
            continue
        matches.append(
            {
                "property": key,
                "name": p["name"],
                "sleeps": p["sleeps"],
                "estimated_total": quote["estimated_total"],
            }
        )
    matches.sort(key=lambda m: (m["sleeps"] - guests, m["estimated_total"]))
    return {"matches": matches, "excluded": excluded}


mcp = FastMCP("old-city-stays")
for _tool in (
    list_properties,
    check_availability,
    quote_stay,
    get_cancellation_refund,
    get_property_location,
    recommend_properties,
):
    mcp.tool()(_tool)

if __name__ == "__main__":
    mcp.run()
