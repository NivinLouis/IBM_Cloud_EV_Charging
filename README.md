# EV Charging Optimization Agent

An intelligent conversational agent that analyzes electric vehicle (EV) charging station data and provides actionable optimization recommendations — built on **IBM Langflow** with **IBM watsonx.ai** (`ibm/granite-3-8b-instruct`).

---

## Overview

With rapid EV adoption, charging stations face high peak demand, uneven usage, and inefficient energy distribution. This agent helps station operators and EV users answer questions like:

- *"What are the peak charging hours at STN-02?"*
- *"When is the best time to charge on a weekday to avoid congestion?"*
- *"What's the expected demand at the Downtown station next Monday?"*
- *"How can I save money on charging with a $5 budget?"*

---

## Architecture

```
User Chat Input
      |
      v
 [Langflow Chat Input]
      |
      v
 [Agent Component]  <---  [IBM watsonx.ai  granite-3-8b-instruct]
      |              <---  [System Prompt]
      |
      +---> [Tool: analyze_charging_patterns]
      |           reads ev_charging_data.csv
      |
      +---> [Tool: recommend_optimal_schedule]
      |           reads ev_charging_data.csv
      |
      +---> [Tool: predict_energy_demand]
      |           reads ev_charging_data.csv
      |
      +---> [Tool: get_cost_optimization_insights]
                  reads ev_charging_data.csv
      |
      v
 [Langflow Chat Output]
```

### Stations in the Dataset

| Station  | Location      | Capacity | Slots |
|----------|---------------|----------|-------|
| STN-01   | Downtown      | 50 kW    | 4     |
| STN-02   | Mall          | 100 kW   | 8     |
| STN-03   | Suburb-North  | 22 kW    | 2     |
| STN-04   | Airport       | 75 kW    | 6     |
| STN-05   | Suburb-South  | 22 kW    | 2     |

### Tariff Periods

| Period          | Hours              | Rate (USD/kWh) |
|-----------------|--------------------|----------------|
| Peak            | 07:00-09:00, 17:00-20:00 | $0.25    |
| Off-Peak        | 09:00-17:00, 20:00-23:00 | $0.15    |
| Super-Off-Peak  | 23:00-07:00        | $0.08          |

---

## Project Structure

```
ev-charging-optimization-plan.md   <- Project plan
requirements.txt                   <- Python dependencies
.env.example                       <- Environment variable template
README.md                          <- This file

data/
  generate_data.py                 <- Synthetic dataset generator
  ev_charging_data.csv             <- Generated dataset (6 months, 5 stations, ~6000 sessions)

tools/
  config.py                        <- Shared constants (tariff rates, data path)
  analyze_charging_patterns.py     <- Tool 1: historical pattern analysis
  recommend_optimal_schedule.py    <- Tool 2: optimal charging schedule
  predict_energy_demand.py         <- Tool 3: 24-hour demand forecast
  cost_optimization_insights.py    <- Tool 4: cost savings recommendations

langflow/
  system_prompt.txt                <- Agent persona and tool-routing instructions
  ev_charging_agent_flow.json      <- Importable Langflow flow (all nodes + edges)
```

---

## Quick Start

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd ev-charging-optimization-agent
pip install -r requirements.txt
```

### 2. Set up environment variables

```bash
cp .env.example .env
# Edit .env and fill in your IBM watsonx.ai credentials
```

Get credentials from [IBM Cloud](https://cloud.ibm.com):
- `WATSONX_API_KEY` — IBM Cloud API key
- `WATSONX_PROJECT_ID` — your watsonx.ai project ID
- `WATSONX_URL` — regional endpoint (default: `https://us-south.ml.cloud.ibm.com`)

### 3. Generate the synthetic dataset

```bash
python data/generate_data.py
```

Expected output:
```
EV Charging Data Generator
========================================
  Generating sessions for STN-01 (Downtown)...
    -> 1,049 sessions generated
  ...
[OK] Dataset saved to: data/ev_charging_data.csv
  Total sessions : 6,016
  Date range     : 2024-01-01 -> 2024-06-30
  Total energy   : 242,590.4 kWh
  Total revenue  : $42,688.54
```

### 4. Test tools locally (optional)

```bash
cd tools
python analyze_charging_patterns.py
python recommend_optimal_schedule.py
python predict_energy_demand.py
python cost_optimization_insights.py
```

### 5. Import into IBM Langflow

1. Open your IBM Langflow instance.
2. Click **New Flow** → **Import from JSON**.
3. Select `langflow/ev_charging_agent_flow.json`.
4. In the **IBM watsonx.ai** node, replace the `{WATSONX_API_KEY}`, `{WATSONX_PROJECT_ID}`, and `{WATSONX_URL}` placeholders with your actual credentials (or set them as Langflow environment variables).
5. Click **Run** and open the **Playground** to start chatting.

---

## Example Conversations

### Pattern Analysis
> **User:** What are the peak charging hours across all stations?
>
> **Agent:** Based on historical data, the top peak hours are 23:00, 12:00, and 20:00 — with average energy demand of 43.8, 43.4, and 42.9 kWh respectively. Overall station utilization is 66.2%. Monday is the busiest day of the week...

### Schedule Recommendation
> **User:** When should I charge at STN-01 on a weekday to save money and avoid crowds?
>
> **Agent:** The best time to charge at STN-01 on a weekday is 23:00-00:00. It's a super-off-peak window ($0.08/kWh) with low average session demand. A typical 15 kWh session would cost just $1.20...

### Demand Forecast
> **User:** Predict demand at the Airport station next Monday.
>
> **Agent:** For STN-04 (Airport) on Monday, I predict a daily total of approximately 1,240 kWh. The peak hour is expected around 08:00. Confidence is highest for midday hours where we have the most historical data...

### Cost Optimization
> **User:** I have a $10 budget. Where and when should I charge today?
>
> **Agent:** Today is Wednesday (weekday). The cheapest window is 01:00-02:00 at $0.08/kWh (super-off-peak). With a $10 budget you can charge up to 125 kWh. Best station at that hour: STN-03 (Suburb-North), which has the lowest demand. This saves you $2.55 (68%) compared to charging during peak hours...

---

## Dataset Schema

| Column             | Type    | Description                                      |
|--------------------|---------|--------------------------------------------------|
| session_id         | string  | Unique session identifier (e.g. STN-01-000042)   |
| station_id         | string  | Station ID (STN-01 through STN-05)               |
| location           | string  | Station location name                            |
| start_time         | datetime| Session start timestamp (YYYY-MM-DD HH:MM:SS)   |
| end_time           | datetime| Session end timestamp                            |
| duration_minutes   | int     | Session duration in minutes                      |
| energy_kwh         | float   | Energy drawn during session (kWh)                |
| tariff_period      | string  | peak / off-peak / super-off-peak                 |
| cost_usd           | float   | Session cost in USD                              |
| day_of_week        | string  | Day name (Monday through Sunday)                 |
| hour_of_day        | int     | Hour session started (0-23)                      |
| is_weekend         | bool    | True for Saturday/Sunday                         |

---

## Tech Stack

| Component       | Technology                                      |
|-----------------|-------------------------------------------------|
| Agent Orchestration | IBM Langflow                               |
| LLM             | IBM watsonx.ai — `ibm/granite-3-8b-instruct`   |
| Tool Backend    | Python 3.10+ with pandas & numpy               |
| Data            | Synthetic CSV (6 months, 5 stations, ~6K rows) |
| Interface       | Langflow Chat Playground                       |

---

## License

MIT License — see LICENSE file for details.
