"""Seed data for the Old City Stays property tools. Constants only."""

PROPERTIES: dict[str, dict] = {
    "market-square-loft": {
        "name": "Market Square Loft",
        "sleeps": 4,
        "bedrooms": 1,
        "bathrooms": 1,
        "nightly_rate": 165,
        "cleaning_fee": 95,
        "dogs_allowed": False,
        "address": "112 Market Square, Knoxville, TN 37902",
        "lat": 35.9660,
        "lng": -83.9208,
        "neighborhood": "Market Square",
    },
    "sequoyah-hills-house": {
        "name": "Sequoyah Hills House",
        "sleeps": 7,
        "bedrooms": 3,
        "bathrooms": 2,
        "nightly_rate": 285,
        "cleaning_fee": 140,
        "dogs_allowed": True,
        "address": "3408 Kingston Pike, Knoxville, TN 37919",
        "lat": 35.9423,
        "lng": -83.9996,
        "neighborhood": "Sequoyah Hills",
    },
    "fort-sanders-flat": {
        "name": "Fort Sanders Flat",
        "sleeps": 5,
        "bedrooms": 2,
        "bathrooms": 1,
        "nightly_rate": 205,
        "cleaning_fee": 110,
        "dogs_allowed": False,
        "address": "1620 Laurel Avenue, Knoxville, TN 37916",
        "lat": 35.9559,
        "lng": -83.9330,
        "neighborhood": "Fort Sanders",
    },
}

PET_FEE = 75
MAX_DOGS = 2
DAMAGE_DEPOSIT = 250

FOOTBALL_SATURDAYS: tuple[str, ...] = ("2027-09-04", "2027-09-18", "2027-10-09")

# (check_in, check_out) pairs. Check-in inclusive, check-out exclusive.
BOOKED: dict[str, list[tuple[str, str]]] = {
    "market-square-loft": [("2027-09-24", "2027-09-27")],
    "sequoyah-hills-house": [("2027-10-08", "2027-10-11")],
    "fort-sanders-flat": [("2027-09-17", "2027-09-19")],
}
