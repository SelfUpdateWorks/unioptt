"""
Living cost estimator for the KDDE Total Cost of Attendance (TCOA) calculator.

Numbeo API integration is OPTIONAL (paid plans start at $260/month).
By default the engine uses the curated static table below which covers all
40 programs in programs.json.  To enable live Numbeo data, set NUMBEO_API_KEY
in .env — the code will fall back to the static table on any error.

Static values represent realistic monthly student budgets in USD
(rent + food + transport + misc) sourced from Numbeo public pages, 2024-Q4.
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
    # Netherlands
    "Delft":    1150.0,
    "Amsterdam":1300.0,
    # Denmark
    "Kongens Lyngby": 1100.0,
    "Copenhagen":     1100.0,
    # UK
    "Cambridge":  1600.0,
    "London":     1800.0,
    "Manchester": 1250.0,
    # France
    "Lyon":      1050.0,
    "Palaiseau": 1200.0,   # École Polytechnique campus
    "Paris":     1400.0,
    # Italy
    "Milan":  1150.0,
    "Turin":  1000.0,
    "Rome":   1050.0,
    # Canada
    "Burnaby": 1400.0,   # Burnaby/Vancouver metro
    "Oshawa":  1050.0,
    "Windsor":  980.0,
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
    # Australia
    "Melbourne": 1450.0,
    "Sydney":    1600.0,
    # Japan
    "Tokyo": 1350.0,
    # Singapore / Hong Kong
    "Singapore": 1700.0,
    "Hong Kong": 1900.0,
    # Turkey (comparison)
    "Istanbul": 550.0,
    "Ankara":   480.0,
}


async def get_city_living_costs(city: str, country: str) -> float:
    """
    Queries the Numbeo City Cost Estimator API.
    Returns estimated total monthly cost (USD) for a single student.
    Falls back to static data on error.
    """
    if not settings.numbeo_api_key:
        return COST_FALLBACKS.get(city, 950.0)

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
