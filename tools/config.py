"""
Shared constants for EV Charging Optimization tools.
"""

import os

# Path to the synthetic dataset (relative to project root)
DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "ev_charging_data.csv")

# Tariff rates (USD per kWh)
TARIFF_RATES = {
    "peak":           0.25,
    "off-peak":       0.15,
    "super-off-peak": 0.08,
}

# Tariff hour schedule: list of (start_hour, end_hour_exclusive, period_name)
TARIFF_SCHEDULE = [
    (7,  9,  "peak"),
    (17, 20, "peak"),
    (9,  17, "off-peak"),
    (20, 23, "off-peak"),
    (23, 24, "super-off-peak"),
    (0,  7,  "super-off-peak"),
]

# Typical session for cost estimation (kWh)
TYPICAL_SESSION_KWH = 15.0

STATION_IDS = ["STN-01", "STN-02", "STN-03", "STN-04", "STN-05"]


def get_tariff(hour: int) -> tuple:
    """Return (period_name, rate_usd_per_kwh) for the given hour (0-23)."""
    for start, end, period in TARIFF_SCHEDULE:
        if start <= hour < end:
            return period, TARIFF_RATES[period]
    return "off-peak", TARIFF_RATES["off-peak"]
