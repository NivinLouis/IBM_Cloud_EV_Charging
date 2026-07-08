# EV Charging Optimization Agent — Plan

## Top-Level Overview

Build a fully functional **Electric Vehicle Charging Optimization Agent** using **IBM Langflow** as
the visual agent orchestrator and **IBM watsonx.ai** (`ibm/granite-3-8b-instruct`) as the reasoning
model. The agent exposes a **chat interface** where EV station operators and users can ask questions
about charging patterns, get optimized schedules, forecast energy demand, and receive cost-saving
recommendations.

The project is greenfield. It produces:
- A **synthetic dataset generator** (Python) that creates a realistic CSV of historical charging events.
- **Four Python tool functions** that perform analysis on that CSV and are registered as Langflow custom tools.
- A **Langflow flow JSON** (`ev_charging_agent_flow.json`) that wires together the watsonx LLM, the four
  tools, and a chat interface — importable into any IBM Langflow instance.
- A **`.env.example`** and **`README.md`** so the project can be set up and demonstrated quickly.

**Out of scope:** real-time grid API integration, user authentication, database persistence.

---

## Sub-Tasks

---

### Sub-Task 1 — Synthetic Data Generator

**Intent**
Create a Python script that generates a realistic CSV dataset of historical EV charging sessions.
This data is the foundation for all four agent tools. Without it, tools cannot be tested or
demonstrated.

**Expected Outcomes**
- `data/generate_data.py` script exists and runs without errors.
- Running the script produces `data/ev_charging_data.csv`.
- The CSV contains at least 6 months of hourly-resolution records across 5 stations with columns:
  `session_id`, `station_id`, `start_time`, `end_time`, `energy_kwh`, `duration_minutes`,
  `tariff_period` (peak/off-peak/super-off-peak), `cost_usd`, `day_of_week`, `hour_of_day`.
- Data includes realistic patterns: higher demand on weekday mornings/evenings, lower demand at night
  and weekends, random noise to simulate real-world variance.

**Todo List**
1. Create the `data/` directory.
2. Write `data/generate_data.py` using `pandas` and `numpy` to generate 6 months of session records.
3. Define 5 stations (`STN-01` through `STN-05`) with different capacity profiles.
4. Assign tariff periods: peak (7–9am, 5–8pm), off-peak (9am–5pm, 8–11pm), super-off-peak (11pm–7am).
5. Compute `cost_usd` from `energy_kwh` × tariff rate (peak: $0.25/kWh, off-peak: $0.15/kWh, super-off-peak: $0.08/kWh).
6. Save output to `data/ev_charging_data.csv`.
7. Print a summary (row count, date range, stations) on completion.

**Relevant Context**
- No existing files. Pure Python — uses only `pandas`, `numpy`, `random`, `datetime`.
- Output path `data/ev_charging_data.csv` is referenced by all four tool files.

**Status:** `[x] done`

---

### Sub-Task 2 — Agent Tool: Charging Pattern Analysis

**Intent**
Implement the first tool function that the Langflow agent will call when asked about historical
usage patterns, peak hours, or station utilization. This tool reads the CSV and returns a
structured summary the LLM can narrate to the user.

**Expected Outcomes**
- `tools/analyze_charging_patterns.py` exists and is importable.
- Function `analyze_charging_patterns(station_id: str = "ALL") -> dict` returns:
  - Top 3 peak hours (by average energy demand).
  - Station utilization rate (% of hours with active sessions).
  - Average session duration and energy per session.
  - Busiest day of week.
- The function can filter by a specific station or aggregate across all stations.
- Output is a plain Python dict (JSON-serializable) so Langflow can pass it to the LLM.

**Todo List**
1. Create `tools/` directory.
2. Write `tools/analyze_charging_patterns.py`.
3. Load `data/ev_charging_data.csv` using `pandas`.
4. Optionally filter rows by `station_id` if not "ALL".
5. Group by `hour_of_day`, compute mean `energy_kwh` — extract top 3 hours.
6. Compute utilization: unique hours with sessions / total hours in dataset range.
7. Compute average `duration_minutes` and `energy_kwh` per session.
8. Identify busiest `day_of_week` by session count.
9. Return structured dict.
10. Add a `if __name__ == "__main__"` block for quick standalone testing.

**Relevant Context**
- Reads `data/ev_charging_data.csv` (produced by Sub-Task 1).
- Uses `pandas` groupby and aggregation.
- Dict keys will appear in the LLM's context — use clear, descriptive key names.

**Status:** `[x] done`

---

### Sub-Task 3 — Agent Tool: Optimal Schedule Recommendation

**Intent**
Implement the second tool that recommends the best time windows for a user to charge their EV
at a given station, balancing low congestion and low tariff cost.

**Expected Outcomes**
- `tools/recommend_optimal_schedule.py` exists and is importable.
- Function `recommend_optimal_schedule(station_id: str, day_type: str = "weekday") -> dict` returns:
  - Top 3 recommended time windows (hour ranges) with reason (low demand + low tariff).
  - Each window includes: hour range, average demand at that hour, tariff period, estimated cost for
    a typical 30-minute / 15 kWh session.
  - Windows ranked by a composite score (lower demand + lower tariff = better).

**Todo List**
1. Write `tools/recommend_optimal_schedule.py`.
2. Load CSV, filter by `station_id` and `day_type` (weekday = Mon–Fri, weekend = Sat–Sun).
3. Group by `hour_of_day`, compute mean `energy_kwh` as a demand proxy.
4. Join with tariff lookup (peak/off-peak/super-off-peak) to get cost per hour.
5. Compute composite score = normalized_demand × 0.5 + normalized_cost × 0.5.
6. Return top 3 lowest-score hours with full context dict.
7. Add standalone test block.

**Relevant Context**
- Reads `data/ev_charging_data.csv`.
- Tariff rates are defined in Sub-Task 1; replicate the same mapping here or import from a shared
  `tools/config.py` constants file.
- `day_type` filtering uses `day_of_week` column.

**Status:** `[x] done`

---

### Sub-Task 4 — Agent Tool: Energy Demand Prediction

**Intent**
Implement the third tool that forecasts the next 24 hours of energy demand for a given station
using historical day-of-week and hour-of-day patterns (rolling average baseline).

**Expected Outcomes**
- `tools/predict_energy_demand.py` exists and is importable.
- Function `predict_energy_demand(station_id: str, target_date: str) -> dict` returns:
  - 24-hour demand forecast (list of `{hour, predicted_kwh, confidence: "low/medium/high"}`).
  - Overall predicted peak hour for the day.
  - Comparison to historical average for that day type.
- Confidence is derived from the number of historical samples available for that hour/day combination.

**Todo List**
1. Write `tools/predict_energy_demand.py`.
2. Load CSV, parse `start_time` to extract `day_of_week` and `hour_of_day`.
3. For `target_date`, determine its `day_of_week`.
4. Group historical data by `day_of_week` + `hour_of_day`, compute mean and std of `energy_kwh`.
5. For each of 24 hours, emit predicted_kwh = mean for that (day_of_week, hour) combo.
6. Assign confidence: high if sample count ≥ 20, medium if ≥ 5, low otherwise.
7. Identify predicted peak hour (max predicted_kwh).
8. Return structured dict with forecast list and summary.
9. Add standalone test block.

**Relevant Context**
- Reads `data/ev_charging_data.csv`.
- `target_date` format: `YYYY-MM-DD` string — derive day_of_week with `datetime.strptime`.
- No external ML library needed — pure pandas groupby statistics are sufficient.

**Status:** `[x] done`

---

### Sub-Task 5 — Agent Tool: Cost Optimization Insights

**Intent**
Implement the fourth tool that identifies the cheapest charging windows across all stations for
the next 24 hours and gives actionable cost-saving recommendations.

**Expected Outcomes**
- `tools/cost_optimization_insights.py` exists and is importable.
- Function `get_cost_optimization_insights(budget_usd: float = 5.0) -> dict` returns:
  - Cheapest 3 time windows today (by tariff period + predicted demand).
  - Estimated savings vs charging during peak hours (% and dollar amount).
  - Station recommendations: which station has lowest predicted demand in cheap windows.
  - A human-readable `summary` string the LLM can quote directly.

**Todo List**
1. Write `tools/cost_optimization_insights.py`.
2. Load CSV, identify today's day-of-week to select correct historical pattern.
3. For each hour 0–23, combine tariff rate with historical average demand for that hour.
4. Rank hours by `cost_per_kwh × avg_demand` (total cost proxy).
5. Select top 3 lowest-cost windows; compute savings vs the peak-hour average cost.
6. Identify best station for each window using per-station demand averages.
7. Build `summary` string: "Charging between X–Y at STN-Z could save you $A vs peak hours."
8. Return structured dict including `summary`.
9. Add standalone test block.

**Relevant Context**
- Reads `data/ev_charging_data.csv`.
- Tariff rates same as Sub-Task 1 constants.
- `summary` key is important — the LLM will use it verbatim in chat responses.

**Status:** `[x] done`

---

### Sub-Task 6 — Langflow Agent Flow (JSON Export)

**Intent**
Define the complete Langflow flow as a JSON file that can be imported into IBM Langflow. This
wires together the watsonx.ai LLM, the four tool components, a system prompt, and the chat I/O.
This is the deliverable that makes the project runnable on IBM Langflow.

**Expected Outcomes**
- `langflow/ev_charging_agent_flow.json` exists and is valid Langflow flow JSON.
- The flow contains:
  - A `ChatInput` component and `ChatOutput` component.
  - An `Agent` component configured with model `ibm/granite-3-8b-instruct` via watsonx.ai.
  - Four `PythonREPLTool` (or `CustomComponent`) tool nodes, one per analysis function.
  - A `Prompt` component containing the system prompt with agent persona and instructions.
  - Correct edges connecting tools → Agent → ChatOutput.
- A `langflow/system_prompt.txt` contains the agent's persona and few-shot instruction text.

**Todo List**
1. Create `langflow/` directory.
2. Write `langflow/system_prompt.txt` defining the agent as "EV Charging Optimization Assistant"
   with instructions on which tool to call for each question type.
3. Research the Langflow flow JSON schema (node types, edge format, component parameter structure)
   to produce a valid importable file.
4. Write `langflow/ev_charging_agent_flow.json` with all nodes and edges fully specified.
5. Ensure watsonx credentials (`WATSONX_API_KEY`, `WATSONX_PROJECT_ID`, `WATSONX_URL`) are
   referenced as environment variable placeholders in the flow, not hardcoded.

**Relevant Context**
- Langflow flow JSON schema: each node has `id`, `type`, `data.node.template` (parameters),
  `position`. Edges connect `source` node output handle to `target` node input handle.
- Tool nodes use `PythonREPLTool` type or `Tool` component — reference Langflow docs for correct
  node type name in current version.
- IBM watsonx component in Langflow: `WatsonxLLM` or `IBMWatsonxAI` — confirm component name
  against installed Langflow version.

**Status:** `[x] done`

---

### Sub-Task 7 — Configuration, Environment Setup, and README

**Intent**
Provide all the scaffolding needed to set up and run the project: dependency file, environment
variable template, and a clear README that explains the project, architecture, setup steps, and
example chat queries.

**Expected Outcomes**
- `requirements.txt` lists all Python dependencies (`pandas`, `numpy`, `python-dotenv`, `langflow`).
- `.env.example` contains placeholder entries for `WATSONX_API_KEY`, `WATSONX_PROJECT_ID`,
  `WATSONX_URL`, and `DATA_PATH`.
- `README.md` contains: project overview, architecture diagram (ASCII or text), setup instructions,
  how to import the Langflow flow, example user questions with expected agent behavior, and data
  schema documentation.

**Todo List**
1. Write `requirements.txt`.
2. Write `.env.example`.
3. Write `README.md` with all sections listed above.
4. Include a "Quick Start" section: clone → `pip install -r requirements.txt` → `python data/generate_data.py` → import flow → chat.

**Relevant Context**
- `.env.example` must NOT contain real credentials.
- README should reference all file paths created in Sub-Tasks 1–6.

**Status:** `[x] done`

---

## File Structure (Final State)

```
ev-charging-optimization-plan.md
requirements.txt
.env.example
README.md
data/
  generate_data.py
  ev_charging_data.csv          ← generated artifact, not committed
tools/
  config.py                     ← shared tariff rate constants
  analyze_charging_patterns.py
  recommend_optimal_schedule.py
  predict_energy_demand.py
  cost_optimization_insights.py
langflow/
  system_prompt.txt
  ev_charging_agent_flow.json
```

---

## Dependency Map

Sub-Tasks must be completed in this order:
1 → 2, 3, 4, 5 (tools depend on the CSV the generator produces)
2, 3, 4, 5 → 6 (flow depends on all tools existing)
1–6 → 7 (README documents everything)
