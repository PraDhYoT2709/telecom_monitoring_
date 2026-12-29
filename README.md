# RAN Monitor
**4G/5G Network Performance Monitoring and Fault Detection System**

A portfolio-ready, educational Network Operations Centre (NOC) simulator for an ECE / telecom interview. It uses LTE-like radio KPIs and explainable threshold rules rather than machine learning. The dashboard monitors 50 simulated cellular sites in five regions, over 30 days of hourly reports.

## Quick start (Windows / VS Code)

1. Extract this ZIP and open the **RAN_Monitor** folder in VS Code.
2. Install Python 3.10–3.12 if needed. In PowerShell, run:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

No activation or admin permissions are necessary. Open **http://localhost:8501** if it does not open automatically. Stop with Ctrl+C. On macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m streamlit run app.py
```

Internet is required for first-time dependency installation. No API keys, cloud services, accounts or external datasets are required. The SQLite database is created and seeded on first run. The initial data uses a fixed demo time range (30 Nov–29 Dec 2026) and seed 42, not the live date.

## What to demonstrate

1. Open **Network overview**. Observe healthy, degraded and offline sites and the health score. The last seeded hour deliberately contains all six fault classes.
2. Open **Cell explorer** and choose CELL-003 (congestion). Compare PRB utilization and throughput, switching KPIs in the trend dropdown. CELL-006 has a missing sample (possible outage).
3. Open **Alert report**, filter severity and export alerts to CSV.
4. Select another historical hour or filter by region.
5. Click **Advance one hour**, or enable **Auto-advance simulation** to add a simulated hour about every 10 seconds. Select Latest to see new samples. This is not a real network feed.

## CLI and tests

After installing dependencies, from the project root use your venv's Python (replace `python` below with the specific path shown above if not activated):

```bash
python cli.py init
python cli.py export --out exports
python cli.py advance
python cli.py evaluate
python -m unittest discover -s tests -v
```

Evaluation compares rule outputs to injected labels, not real data. A high synthetic score does not establish real-world accuracy. To reset, stop the application and delete the generated `data/network.db` file, then restart. This deletes local simulation history.

## Architecture

```mermaid
flowchart LR
  A[Simulator] --> B[Expected schedule]
  A --> C[Received telemetry]
  B --> D[(SQLite)]
  C --> D
  D --> E[Left join by site and hour]
  E --> F[Rule engine]
  F --> G[Health score and suspected faults]
  G --> H[Streamlit dashboard]
  G --> I[CSV report]
```

## Project structure

| File | Responsibility |
|---|---|
| app.py | Three-tab monitoring dashboard |
| cli.py | Initialize, advance, evaluate and export |
| ran_monitor/simulator.py | Synthetic KPI creation and fault injection |
| ran_monitor/store.py | SQLite schema, history, snapshots and inserts |
| ran_monitor/rules.py | Configurable thresholds, rules and scoring |
| ran_monitor/analysis.py | Apply rules to each expected site-hour |
| data/ | Example CSV files; generated database stays local |
| tests/test_monitor.py | Automated core logic and database tests |
| docs/PROJECT_REPORT.md | Detailed project report, requirements and design |
| docs/INTERVIEW_GUIDE.md | Telecom fundamentals, questions and demo script |
| docs/DATA_DICTIONARY.md | KPI units, SQL schema and thresholds |
| docs/TEST_RESULTS.txt | Actual test and synthetic evaluation output |

## Limitations

Not a real 4G/5G network, no actual alarms, subscriber data or network access. Radio thresholds are illustrative, KPI combinations suggest possible causes rather than prove root causes, and the health score is a heuristic. No user authentication or distributed processing. Designed for a local single-user demo.
