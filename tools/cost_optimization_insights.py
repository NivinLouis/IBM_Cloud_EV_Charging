"""
Tool: Cost Optimization Insights
Identifies the cheapest charging windows for today, estimates savings vs peak,
and recommends the best station for each window.

Usage:
    result = get_cost_optimization_insights(budget_usd=5.0)
"""

import pandas as pd
from datetime import datetime
from config import DATA_PATH, TARIFF_RATES, TYPICAL_SESSION_KWH, get_tariff


def get_cost_optimization_insights(budget_usd: float = 5.0) -> dict:
    """
    Return cost optimization insights for EV charging based on today's day type.

    Args:
        budget_usd: User's budget per charging session in USD.

    Returns:
        dict with:
            - today_day_of_week
            - day_type               weekday or weekend
            - cheapest_windows       top-3 {hour_range, tariff_period, rate_usd_kwh,
                                            est_cost_usd, best_station, avg_demand_kwh,
                                            potential_savings_usd, savings_pct}
            - peak_hour_cost_usd     cost of a typical session during peak hours
            - max_kwh_for_budget     max energy user can charge within budget (in cheapest window)
            - summary                plain-English actionable recommendation
    """
    df = pd.read_csv(DATA_PATH, parse_dates=["start_time"])
    df["day_of_week"] = df["start_time"].dt.strftime("%A")

    today_dow = datetime.today().strftime("%A")
    is_weekend = datetime.today().weekday() >= 5
    day_type = "weekend" if is_weekend else "weekday"

    # Filter to matching day-of-week pattern
    dow_df = df[df["day_of_week"] == today_dow]
    if dow_df.empty:
        # Fallback: use all data
        dow_df = df

    # Per-station, per-hour average demand
    station_hourly = (
        dow_df.groupby(["station_id", "hour_of_day"])["energy_kwh"]
        .mean()
        .reset_index()
    )
    station_hourly.columns = ["station_id", "hour_of_day", "avg_demand_kwh"]

    # Network-wide hourly demand
    network_hourly = (
        dow_df.groupby("hour_of_day")["energy_kwh"]
        .mean()
        .reset_index()
    )
    network_hourly.columns = ["hour_of_day", "avg_demand_kwh"]

    # Attach tariff to each hour
    network_hourly["tariff_period"] = network_hourly["hour_of_day"].apply(lambda h: get_tariff(h)[0])
    network_hourly["rate_usd_kwh"]  = network_hourly["hour_of_day"].apply(lambda h: get_tariff(h)[1])
    network_hourly["cost_proxy"]    = network_hourly["avg_demand_kwh"] * network_hourly["rate_usd_kwh"]
    network_hourly["est_cost_usd"]  = round(TYPICAL_SESSION_KWH * network_hourly["rate_usd_kwh"], 2)

    # Peak hour baseline cost (average of peak-tariff hours)
    peak_df = network_hourly[network_hourly["tariff_period"] == "peak"]
    peak_hour_cost_usd = round(
        TYPICAL_SESSION_KWH * TARIFF_RATES["peak"], 2
    )

    # Top 3 cheapest windows
    top3 = network_hourly.nsmallest(3, "cost_proxy")

    cheapest_windows = []
    for _, row in top3.iterrows():
        h = int(row["hour_of_day"])
        hour_range = f"{h:02d}:00 - {(h + 1) % 24:02d}:00"

        # Best station at this hour = lowest avg demand
        stations_at_hour = station_hourly[station_hourly["hour_of_day"] == h]
        if not stations_at_hour.empty:
            best_station = stations_at_hour.loc[
                stations_at_hour["avg_demand_kwh"].idxmin(), "station_id"
            ]
        else:
            best_station = "Any"

        savings = round(peak_hour_cost_usd - row["est_cost_usd"], 2)
        savings_pct = round((savings / peak_hour_cost_usd) * 100, 1) if peak_hour_cost_usd > 0 else 0

        cheapest_windows.append({
            "hour_range":           hour_range,
            "tariff_period":        row["tariff_period"],
            "rate_usd_kwh":         row["rate_usd_kwh"],
            "est_cost_usd":         row["est_cost_usd"],
            "best_station":         best_station,
            "avg_demand_kwh":       round(row["avg_demand_kwh"], 3),
            "potential_savings_usd": savings,
            "savings_pct":          savings_pct,
        })

    max_kwh = round(budget_usd / cheapest_windows[0]["rate_usd_kwh"], 1) if cheapest_windows else 0

    # Build summary
    if cheapest_windows:
        w = cheapest_windows[0]
        summary = (
            f"Today is {today_dow} ({day_type}). "
            f"Cheapest charging window: {w['hour_range']} at {w['tariff_period']} rate "
            f"(${w['rate_usd_kwh']:.2f}/kWh). "
            f"A {int(TYPICAL_SESSION_KWH)} kWh session costs ~${w['est_cost_usd']:.2f}, "
            f"saving ${w['potential_savings_usd']:.2f} ({w['savings_pct']}%) vs peak hours. "
            f"Recommended station: {w['best_station']}. "
            f"With a ${budget_usd:.2f} budget you can charge up to {max_kwh} kWh."
        )
    else:
        summary = "Unable to compute insights — no data available."

    return {
        "today_day_of_week":  today_dow,
        "day_type":           day_type,
        "cheapest_windows":   cheapest_windows,
        "peak_hour_cost_usd": peak_hour_cost_usd,
        "max_kwh_for_budget": max_kwh,
        "summary":            summary,
    }


if __name__ == "__main__":
    import json
    print("=== Cost Optimization Insights (budget $5) ===")
    result = get_cost_optimization_insights(budget_usd=5.0)
    print(json.dumps(result, indent=2))
