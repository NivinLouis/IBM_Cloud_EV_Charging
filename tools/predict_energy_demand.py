"""
Tool: Energy Demand Prediction
Forecasts the next 24-hour energy demand for a given station using
day-of-week + hour-of-day historical baseline averages.

Usage:
    result = predict_energy_demand("STN-01", "2024-08-15")
    result = predict_energy_demand("ALL",    "2024-08-15")
"""

import pandas as pd
from datetime import datetime
from config import DATA_PATH


def predict_energy_demand(station_id: str = "ALL", target_date: str = "") -> dict:
    """
    Predict 24-hour energy demand for a station on a given date.

    Args:
        station_id:  Specific station or "ALL" for network aggregate.
        target_date: Date string in YYYY-MM-DD format.

    Returns:
        dict with:
            - station_id
            - target_date
            - day_of_week
            - forecast             list of 24 {hour, predicted_kwh, confidence}
            - predicted_peak_hour  hour with highest predicted demand
            - daily_total_kwh      sum of all 24 predicted values
            - historical_avg_kwh   historical daily average for this day type
            - vs_historical_pct    % difference vs historical average
    """
    if not target_date:
        target_date = datetime.today().strftime("%Y-%m-%d")

    try:
        target_dt = datetime.strptime(target_date, "%Y-%m-%d")
    except ValueError:
        return {"error": f"Invalid date format '{target_date}'. Use YYYY-MM-DD."}

    target_dow = target_dt.strftime("%A")  # e.g. "Monday"

    df = pd.read_csv(DATA_PATH, parse_dates=["start_time"])

    if station_id != "ALL":
        df = df[df["station_id"] == station_id]
        if df.empty:
            return {"error": f"No data found for station '{station_id}'."}

    df["day_of_week"] = df["start_time"].dt.strftime("%A")

    # Group by (day_of_week, hour_of_day) → mean and std of energy_kwh and sample count
    grouped = (
        df.groupby(["day_of_week", "hour_of_day"])["energy_kwh"]
        .agg(mean="mean", std="std", count="count")
        .reset_index()
    )

    # Historical average daily total for this day-of-week
    dow_data = grouped[grouped["day_of_week"] == target_dow]
    historical_avg_kwh = round(dow_data["mean"].sum(), 2)

    # Build 24-hour forecast
    forecast = []
    for hour in range(24):
        match = dow_data[dow_data["hour_of_day"] == hour]
        if not match.empty:
            row = match.iloc[0]
            predicted_kwh = round(row["mean"], 3)
            count = int(row["count"])
        else:
            predicted_kwh = 0.0
            count = 0

        # Confidence based on sample size
        if count >= 20:
            confidence = "high"
        elif count >= 5:
            confidence = "medium"
        else:
            confidence = "low"

        forecast.append({
            "hour":          hour,
            "hour_label":    f"{hour:02d}:00",
            "predicted_kwh": predicted_kwh,
            "confidence":    confidence,
            "sample_count":  count,
        })

    daily_total_kwh = round(sum(f["predicted_kwh"] for f in forecast), 2)
    peak_entry = max(forecast, key=lambda f: f["predicted_kwh"])
    predicted_peak_hour = peak_entry["hour"]

    vs_historical_pct = (
        round(((daily_total_kwh - historical_avg_kwh) / historical_avg_kwh) * 100, 1)
        if historical_avg_kwh > 0 else 0.0
    )

    return {
        "station_id":         station_id,
        "target_date":        target_date,
        "day_of_week":        target_dow,
        "forecast":           forecast,
        "predicted_peak_hour": predicted_peak_hour,
        "daily_total_kwh":    daily_total_kwh,
        "historical_avg_kwh": historical_avg_kwh,
        "vs_historical_pct":  vs_historical_pct,
    }


if __name__ == "__main__":
    import json
    print("=== STN-01, Monday ===")
    result = predict_energy_demand("STN-01", "2024-09-02")
    # Print summary only (forecast list is long)
    summary = {k: v for k, v in result.items() if k != "forecast"}
    print(json.dumps(summary, indent=2))
    print(f"  Forecast (first 6 hours): {result['forecast'][:6]}")
