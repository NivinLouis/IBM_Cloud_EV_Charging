"""
EV Charging Synthetic Data Generator
Generates 6 months of realistic EV charging session records across 5 stations.

Output: data/ev_charging_data.csv
"""

import os
import random
import numpy as np
import pandas as pd
from datetime import datetime, timedelta

# ── Reproducibility ────────────────────────────────────────────────────────────
SEED = 42
random.seed(SEED)
np.random.seed(SEED)

# ── Configuration ──────────────────────────────────────────────────────────────
OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "ev_charging_data.csv")

STATIONS = {
    "STN-01": {"capacity_kw": 50,  "slots": 4, "location": "Downtown"},
    "STN-02": {"capacity_kw": 100, "slots": 8, "location": "Mall"},
    "STN-03": {"capacity_kw": 22,  "slots": 2, "location": "Suburb-North"},
    "STN-04": {"capacity_kw": 75,  "slots": 6, "location": "Airport"},
    "STN-05": {"capacity_kw": 22,  "slots": 2, "location": "Suburb-South"},
}

# Tariff periods and rates (USD per kWh)
TARIFF_SCHEDULE = [
    # (start_hour_inclusive, end_hour_exclusive, period_name, rate_usd_per_kwh)
    (7,  9,  "peak",           0.25),
    (17, 20, "peak",           0.25),
    (9,  17, "off-peak",       0.15),
    (20, 23, "off-peak",       0.15),
    (23, 24, "super-off-peak", 0.08),
    (0,  7,  "super-off-peak", 0.08),
]

# Sessions per hour baseline (will be scaled by demand profile)
# Keys: hour_of_day 0–23 → base probability of a session starting in that hour
def _hourly_demand_profile(station_id: str, is_weekend: bool) -> np.ndarray:
    """
    Returns a 24-element array of relative session-start probabilities for each hour.
    Different stations and day types have different profiles.
    """
    # Default weekday profile: peaks at morning commute (7-9) and evening (17-20)
    weekday = np.array([
        0.05, 0.03, 0.02, 0.02, 0.03, 0.05,  # 0–5
        0.10, 0.30, 0.40, 0.25, 0.20, 0.18,  # 6–11
        0.20, 0.18, 0.20, 0.22, 0.35, 0.45,  # 12–17
        0.40, 0.30, 0.20, 0.15, 0.10, 0.07,  # 18–23
    ])
    weekend = np.array([
        0.04, 0.02, 0.02, 0.02, 0.02, 0.04,  # 0–5 (flatter profile)
        0.06, 0.10, 0.18, 0.25, 0.30, 0.28,  # 6–11
        0.26, 0.24, 0.22, 0.24, 0.26, 0.22,  # 12–17
        0.20, 0.16, 0.12, 0.10, 0.08, 0.05,  # 18–23
    ])
    # Airport has higher overnight demand
    if station_id == "STN-04":
        weekday[[0, 1, 2, 3, 4, 5]] += 0.15
        weekend[[0, 1, 2, 3, 4, 5]] += 0.15

    # Mall peaks at midday weekends
    if station_id == "STN-02" and is_weekend:
        weekend[[10, 11, 12, 13, 14]] += 0.20

    base = weekend if is_weekend else weekday
    # Normalise to sum to 1
    return base / base.sum()


def _get_tariff(hour: int):
    """Return (period_name, rate_usd_per_kwh) for the given hour."""
    for start, end, period, rate in TARIFF_SCHEDULE:
        if start <= hour < end:
            return period, rate
    return "off-peak", 0.15


def _generate_sessions(station_id: str, cfg: dict, start_date: datetime, end_date: datetime):
    """Generate all charging sessions for one station over the date range."""
    records = []
    session_counter = 0
    capacity_kw = cfg["capacity_kw"]
    slots = cfg["slots"]

    current_day = start_date
    while current_day < end_date:
        is_weekend = current_day.weekday() >= 5  # 5=Sat, 6=Sun
        profile = _hourly_demand_profile(station_id, is_weekend)

        for hour in range(24):
            # Number of sessions starting in this hour (Poisson-distributed)
            base_lambda = profile[hour] * slots * 1.5
            n_sessions = np.random.poisson(base_lambda)
            n_sessions = min(n_sessions, slots)  # cap at available slots

            for _ in range(n_sessions):
                session_counter += 1
                # Start time: random minute within this hour
                start_minute = random.randint(0, 59)
                start_time = current_day + timedelta(hours=hour, minutes=start_minute)

                # Duration: 15–90 min, normally distributed around 45 min
                duration_minutes = max(15, int(np.random.normal(45, 20)))
                duration_minutes = min(duration_minutes, 120)

                end_time = start_time + timedelta(minutes=duration_minutes)

                # Energy drawn: depends on capacity, duration, random efficiency factor
                max_energy = capacity_kw * (duration_minutes / 60)
                efficiency = np.random.uniform(0.6, 0.95)
                energy_kwh = round(max_energy * efficiency, 3)

                # Tariff at session start
                tariff_period, rate = _get_tariff(hour)
                cost_usd = round(energy_kwh * rate, 4)

                records.append({
                    "session_id":        f"{station_id}-{session_counter:06d}",
                    "station_id":        station_id,
                    "location":          cfg["location"],
                    "start_time":        start_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "end_time":          end_time.strftime("%Y-%m-%d %H:%M:%S"),
                    "duration_minutes":  duration_minutes,
                    "energy_kwh":        energy_kwh,
                    "tariff_period":     tariff_period,
                    "cost_usd":          cost_usd,
                    "day_of_week":       current_day.strftime("%A"),
                    "hour_of_day":       hour,
                    "is_weekend":        is_weekend,
                })

        current_day += timedelta(days=1)

    return records


def main():
    start_date = datetime(2024, 1, 1)
    end_date   = datetime(2024, 7, 1)  # 6 months

    all_records = []
    for station_id, cfg in STATIONS.items():
        print(f"  Generating sessions for {station_id} ({cfg['location']})...")
        records = _generate_sessions(station_id, cfg, start_date, end_date)
        all_records.extend(records)
        print(f"    -> {len(records):,} sessions generated")

    df = pd.DataFrame(all_records)
    df.sort_values("start_time", inplace=True)
    df.reset_index(drop=True, inplace=True)

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)

    print(f"\n[OK] Dataset saved to: {OUTPUT_PATH}")
    print(f"  Total sessions : {len(df):,}")
    print(f"  Date range     : {df['start_time'].min()} -> {df['start_time'].max()}")
    print(f"  Stations       : {sorted(df['station_id'].unique())}")
    print(f"  Tariff periods : {df['tariff_period'].value_counts().to_dict()}")
    print(f"  Total energy   : {df['energy_kwh'].sum():,.1f} kWh")
    print(f"  Total revenue  : ${df['cost_usd'].sum():,.2f}")


if __name__ == "__main__":
    print("EV Charging Data Generator")
    print("=" * 40)
    main()
