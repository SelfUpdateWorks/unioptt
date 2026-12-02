"""
Living cost estimator for the Unioptt Total Cost of Attendance (TCOA) calculator.

Numbeo API integration is OPTIONAL (paid plans start at $260/month).
By default the engine uses the curated static table below, which covers every
city in programs.json (94 programs / 69 cities).  To enable live Numbeo data,
set NUMBEO_API_KEY in .env — the code falls back to the static table on any error.

Static values represent realistic monthly student budgets in USD
(rent + food + transport + misc) sourced from Numbeo public pages, 2024-Q4.
Any city not in the table falls back to a conservative $950/mo default; the
table is kept complete so that default is never silently used for a live program.
"""
import httpx
from app.config import get_settings

settings = get_settings()

# ── Curated static table — covers all cities in programs.json ─────────────────
# Source: Numbeo public city index, Q4-2024, single student budget.
COST_FALLBACKS: dict[str, float] = {
    # Germany
    "Aachen":    850.0,
    "Berlin":    980.0,
    "Hamburg":  1050.0,
    "Munich":   1100.0,
    "Bielefeld": 820.0,
    "Bonn":      950.0,
    "Cologne":   980.0,
    "Dresden":   850.0,
    "Frankfurt":1080.0,
    "Heidelberg":1000.0,
    "Karlsruhe": 950.0,
    "Mannheim":  950.0,
    "Stuttgart":1050.0,
    "Weimar":    820.0,

    # ── DAAD harvest, 3 December 2026 ─────────────────────────────────────
    # Left at zero deliberately. Numbeo publishes no estimate for most of
    # these towns — the pages say "Do you live in Koblenz? Add data" and point
    # to a larger neighbour instead, which means too few contributions to
    # compute one. Numbeo declining to give a figure is not a reason for us to
    # invent one; these fall through to COUNTRY_DEFAULTS below.
    #
    # Anyone filling these in should use a *student* budget including rent, to
    # match the rest of the table. Numbeo's own "single person, excluding
    # rent" figure for Germany is $1,103 (Dec 2026) and is NOT comparable:
    # with rent it lands far above every German city listed above, because it
    # describes a working adult living alone rather than a student sharing.
    # Cities added when the catalogue grew from 94 to 394 programmes. Ordered
    # by how many programmes sit in each, so the first entries are worth the
    # most. Figures are monthly student budgets in USD (rent + food +
    # transport + misc) from Numbeo's public city pages.
    #
    # A zero means NOT YET LOOKED UP, and the lookup below treats it as
    # missing rather than free — leave it at zero rather than guessing. Small
    # towns are often absent from Numbeo altogether; that is a real gap and
    # the interface says "estimated" instead of inventing a number.
    #
    # Sanity check: the German cities above run from 820 (Bielefeld, Weimar)
    # to 1,100 (Munich). Small towns should land below that range, not above.
    "Freiberg":            0.0,   # 20 programmes
    "Koblenz":             0.0,   # 16
    "Chemnitz":            0.0,   # 16
    "Schwäbisch Gmünd":    0.0,   # 15
    "Bamberg":             0.0,   # 11
    "Bayreuth":            0.0,   # 11
    "Braunschweig":        0.0,   # 9
    "Konstanz":            0.0,   # 8
    "Osnabrück":           0.0,   # 7
    "Bochum":              0.0,   # 7
    "Mainz":               0.0,   # 7
    "Hannover":            0.0,   # 6
    "Wolfenbüttel":        0.0,   # 6
    "Heilbronn":           0.0,   # 5
    "Weingarten":          0.0,   # 5

    # Netherlands
    "Delft":    1150.0,
    "Amsterdam":1300.0,
    "Eindhoven":1150.0,
    "Groningen":1050.0,
    "Leiden":   1200.0,
    "Maastricht":1100.0,
    # Denmark
    "Kongens Lyngby": 1100.0,
    "Copenhagen":     1100.0,
    # UK
    "Cambridge":  1600.0,
    "London":     1800.0,
    "Manchester": 1250.0,
    "Bath":       1350.0,
    "Birmingham": 1200.0,
    "Bristol":    1350.0,
    "Coventry":   1150.0,
    "Edinburgh":  1400.0,
    "Glasgow":    1200.0,
    "Leeds":      1150.0,
    "Nottingham": 1150.0,
    # Ireland
    "Dublin": 1650.0,
    "Cork":   1300.0,
    # France
    "Lyon":      1050.0,
    "Palaiseau": 1200.0,   # École Polytechnique campus
    "Paris":     1400.0,
    # Italy
    "Milan":  1150.0,
    "Turin":  1000.0,
    "Rome":   1050.0,
    "Bologna":1050.0,
    "Trento":  950.0,
    # Canada
    "Burnaby": 1400.0,   # Burnaby/Vancouver metro
    "Oshawa":  1050.0,
    "Windsor":  980.0,
    "Kingston":1050.0,
    "Montreal":1200.0,
    "Ottawa":  1250.0,
    "Toronto": 1600.0,
    "Vancouver":1550.0,
    "Waterloo":1150.0,
    # USA
    "Albany":              950.0,
    "Cortland":            900.0,
    "Harrisburg, PA":      950.0,
    "Irvine":             1700.0,
    "Mechanicsburg, PA":   900.0,
    "New York":           2200.0,
    "Reading, PA":         900.0,
    "St. Louis":           980.0,
    "Stevenson, MD":       950.0,
    "Waukesha, WI":        880.0,
    "Bloomington":        1150.0,   # Indiana University
    "Tempe":              1300.0,   # Arizona State University
    "West Lafayette":     1050.0,   # Purdue University
    # Australia
    "Melbourne": 1450.0,
    "Sydney":    1600.0,
    "Canberra":  1400.0,
    # Japan
    "Tokyo": 1350.0,
    # Singapore / Hong Kong
    "Singapore": 1700.0,
    "Hong Kong": 1900.0,
    # Turkey (comparison)
    "Istanbul": 550.0,
    "Ankara":   480.0,
}


# ── Country defaults for cities the table does not list ──────────────────────
# Status: Inferred. Not measured, and derived rather than sourced.
#
# Reasoning, so it can be argued with: the German cities above run 820–1,100
# USD as student budgets including rent, and the cheapest of them — Bielefeld,
# Weimar, Dresden at 820 — are already small cities. The towns the catalogue
# added (Freiberg, Wolfenbüttel, Clausthal-Zellerfeld) are smaller again, so
# the low end of the observed range is a better estimate for them than the
# global default. A single global 950 was making the cheapest real options
# look dearer than the expensive ones, which inverted the product's clearest
# finding: that German programmes are the value outlier.
#
# Replace a country entry with a city figure as soon as one exists. A default
# is a placeholder for a measurement, not a substitute for it.
COUNTRY_DEFAULTS: dict[str, float] = {
    "Germany": 800.0,
}
GLOBAL_DEFAULT = 950.0


def country_default(country: str) -> float:
    return COUNTRY_DEFAULTS.get((country or "").strip(), GLOBAL_DEFAULT)


async def get_city_living_costs(city: str, country: str) -> float:
    """
    Queries the Numbeo City Cost Estimator API.
    Returns estimated total monthly cost (USD) for a single student.
    Falls back to static data on error.
    """
    if not settings.numbeo_api_key:
        # A zero in the table means "not looked up yet", not "free". Treating
        # it as a cost would make the cheapest-looking option one nobody has
        # priced, which is the opposite of what the table is for.
        return COST_FALLBACKS.get(city) or country_default(country)

    url = "https://www.numbeo.com/api/city_cost_estimator"
    params = {
        "api_key": settings.numbeo_api_key,
        "query": f"{city}, {country}",
        "members": 1,
        "children": 0,
        "include_rent": True,
        "currency": "USD",
    }

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(url, params=params)
            if response.status_code == 200:
                data = response.json()
                return float(data.get("overall_estimate", COST_FALLBACKS.get(city, 950.0)))
    except Exception:
        pass

    return COST_FALLBACKS.get(city, 950.0)
