"""
Tool: Optimal Charging Schedule Recommendation
Recommends the top 3 best time windows to charge at a given station,
balancing low demand congestion and low tariff cost.

Usage:
    result = recommend_optimal_schedule("STN-01", day_type="weekday")
    result = recommend_optimal_schedule("ALL",    day_type="weekend")
"""

import pandas as pd
from config import DATA_PATH, TARIFF_RATES, TYPICAL_SESSION_KWH, get_tariff


def recommend_optimal_schedule(station_id: str = "ALL", day_type: str = "weekday") -> dict:
    """
    Recommend optimal EV charging time windows.

    Args:
        station_id: Specific station or "ALL" for network-wide recommendation.
        day_type:   "weekday" (Mon-Fri) or "weekend" (Sat-Sun).

    Returns:
        dict with:
            - station_id
            - day_type
            - recommendations  list of top-3 {hour_range, avg_demand_kwh, tariff_period,
                                               tariff_rate_usd_kwh, estimated_cost_usd,
                                               composite_score, reason}
            - summary          plain-English summary string
    """
    df = pd.read_csv(DATA_PATH, parse_dates=["start_time"])

    # Filter by day type
    if day_type == "weekday":
        df = df[~df["is_weekend"]]
    elif day_type == "weekend":
        df = df[df["is_weekend"]]
    else:
        return {"error": f"Invalid day_type '{day_type}'. Use 'weekday' or 'weekend'."}

    # Filter by station
    if station_id != "ALL":
        df = df[df["station_id"] == station_id]
        if df.empty:
            return {"error": f"No data found for station '{station_id}' on {day_type}s."}

    # Average demand per hour
    hourly_demand = df.groupby("hour_of_day")["energy_kwh"].mean().reset_index()
    hourly_demand.columns = ["hour_of_day", "avg_demand_kwh"]

    # Attach tariff info
    hourly_demand["tariff_period"] = hourly_demand["hour_of_day"].apply(
        lambda h: get_tariff(h)[0]
    )
    hourly_demand["tariff_rate"] = hourly_demand["hour_of_day"].apply(
        lambda h: get_tariff(h)[1]
    )
    hourly_demand["estimated_cost_usd"] = round(
        TYPICAL_SESSION_KWH * hourly_demand["tariff_rate"], 2
    )

    # Normalise demand and cost to [0, 1] for composite score
    d_min, d_max = hourly_demand["avg_demand_kwh"].min(), hourly_demand["avg_demand_kwh"].max()
    c_min, c_max = hourly_demand["tariff_rate"].min(), hourly_demand["tariff_rate"].max()

    demand_range = d_max - d_min if d_max != d_min else 1
    cost_range   = c_max - c_min if c_max != c_min else 1

    hourly_demand["norm_demand"] = (hourly_demand["avg_demand_kwh"] - d_min) / demand_range
    hourly_demand["norm_cost"]   = (hourly_demand["tariff_rate"]   - c_min) / cost_range
    hourly_demand["score"]       = (hourly_demand["norm_demand"] * 0.5 + hourly_demand["norm_cost"] * 0.5)

    top3 = hourly_demand.nsmallest(3, "score")

    recommendations = []
    for _, row in top3.iterrows():
        h = int(row["hour_of_day"])
        hour_range = f"{h:02d}:00 - {(h + 1) % 24:02d}:00"
        reason = (
            f"{row['tariff_period'].replace('-', ' ').title()} tariff "
            f"(${row['tariff_rate']:.2f}/kWh) with low average demand "
            f"({row['avg_demand_kwh']:.2f} kWh/session)"
        )
        recommendations.append({
            "hour_range":          hour_range,
            "avg_demand_kwh":      round(row["avg_demand_kwh"], 3),
            "tariff_period":       row["tariff_period"],
            "tariff_rate_usd_kwh": row["tariff_rate"],
            "estimated_cost_usd":  round(row["estimated_cost_usd"], 2),
            "composite_score":     round(row["score"], 4),
            "reason":              reason,
        })

    best = recommendations[0]
    summary = (
        f"Best time to charge at {station_id} on a {day_type}: "
        f"{best['hour_range']} ({best['tariff_period']}, "
        f"est. ${best['estimated_cost_usd']:.2f} for a {int(TYPICAL_SESSION_KWH)} kWh session)."
    )

    return {
        "station_id":      station_id,
        "day_type":        day_type,
        "recommendations": recommendations,
        "summary":         summary,
    }


if __name__ == "__main__":
    import json
    print("=== STN-02 Weekday ===")
    print(json.dumps(recommend_optimal_schedule("STN-02", "weekday"), indent=2))
    print("\n=== ALL Weekend ===")
    print(json.dumps(recommend_optimal_schedule("ALL", "weekend"), indent=2))
