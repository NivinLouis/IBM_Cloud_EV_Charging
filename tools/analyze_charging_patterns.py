"""
Tool: Charging Pattern Analysis
Returns peak usage hours, station utilization, session stats, and busiest day.

Usage:
    result = analyze_charging_patterns(station_id="ALL")
    result = analyze_charging_patterns(station_id="STN-01")
"""

import pandas as pd
from config import DATA_PATH


def analyze_charging_patterns(station_id: str = "ALL") -> dict:
    """
    Analyze historical EV charging data to surface key patterns.

    Args:
        station_id: Specific station (e.g. "STN-01") or "ALL" for aggregate view.

    Returns:
        dict with keys:
            - station_id
            - total_sessions
            - top_peak_hours        list of top-3 {hour, avg_energy_kwh}
            - utilization_rate_pct  % of possible hours that had at least one session
            - avg_session_duration_min
            - avg_energy_per_session_kwh
            - busiest_day_of_week
            - tariff_breakdown      {period: session_count}
    """
    df = pd.read_csv(DATA_PATH, parse_dates=["start_time", "end_time"])

    if station_id != "ALL":
        df = df[df["station_id"] == station_id]
        if df.empty:
            return {"error": f"No data found for station '{station_id}'."}

    total_sessions = len(df)

    # Top 3 peak hours by average energy drawn
    hourly_avg = (
        df.groupby("hour_of_day")["energy_kwh"]
        .mean()
        .sort_values(ascending=False)
        .head(3)
        .reset_index()
    )
    top_peak_hours = [
        {"hour": int(row.hour_of_day), "avg_energy_kwh": round(row.energy_kwh, 3)}
        for row in hourly_avg.itertuples()
    ]

    # Utilization rate: unique (date, hour) pairs with sessions / total possible slots
    df["date"] = df["start_time"].dt.date
    unique_active_slots = df.groupby(["date", "hour_of_day"]).size().shape[0]
    date_range_days = (df["start_time"].dt.date.max() - df["start_time"].dt.date.min()).days + 1
    total_possible_slots = date_range_days * 24
    utilization_rate_pct = round((unique_active_slots / total_possible_slots) * 100, 2)

    # Average session stats
    avg_duration = round(df["duration_minutes"].mean(), 1)
    avg_energy = round(df["energy_kwh"].mean(), 3)

    # Busiest day of week by session count
    busiest_day = df["day_of_week"].value_counts().idxmax()

    # Tariff breakdown
    tariff_breakdown = df["tariff_period"].value_counts().to_dict()

    return {
        "station_id":                 station_id,
        "total_sessions":             total_sessions,
        "top_peak_hours":             top_peak_hours,
        "utilization_rate_pct":       utilization_rate_pct,
        "avg_session_duration_min":   avg_duration,
        "avg_energy_per_session_kwh": avg_energy,
        "busiest_day_of_week":        busiest_day,
        "tariff_breakdown":           tariff_breakdown,
    }


if __name__ == "__main__":
    import json
    print("=== ALL STATIONS ===")
    print(json.dumps(analyze_charging_patterns("ALL"), indent=2))
    print("\n=== STN-01 ===")
    print(json.dumps(analyze_charging_patterns("STN-01"), indent=2))
