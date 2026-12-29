# Project report — RAN Monitor

## Abstract
Mobile network operators monitor radio KPIs across many cells. This project demonstrates an offline NOC-style workflow with a synthetic network of 50 cellular sites and 720 hourly reporting slots per site (36,000 expected site-hours). It detects abnormalities by comparing individual and combined KPIs with configurable thresholds, flags missing samples, produces probable fault categories and provides trends and downloadable reports. It intentionally avoids ML so each decision is auditable.

## Problem statement
Raw time-series KPI values are difficult to interpret at scale. Network engineers need to prioritize cells, see the evidence behind anomalies and decide what to investigate next. The demo addresses this through threshold rules and a health overview.

## Scope and functional requirements
- Generate reproducible readings, site identifiers and region labels.
- Persist scheduled hours and actual telemetry separately.
- Detect missing reporting slots even when no corresponding KPI row exists.
- Classify coverage, interference, congestion, handover and radio-link faults; flag isolated KPI breaches.
- Display multiple alerts per cell if rules overlap.
- Show network summary, regional filters, individual cell trends and severity-filtered reports.
- Support simulation advance and CSV exports. The clock is simulated, not wall-clock data.

## Implementation
1. **Simulator:** deterministic random seeds per site/hour. A cosine-based daily busy-hour cycle raises PRB utilization and lowers throughput. Independently injected faults perturb relevant metrics; a scheduled final-hour showcase makes demonstrations reproducible. The simulator does not model OFDM waveforms, RF propagation or LTE protocol signalling.
2. **Storage:** SQLite relational tables have composite site/timestamp keys. A LEFT JOIN from expected rows to telemetry reveals missing data. The independent simulation_truth table is used only by the evaluation command; it is never passed to detection.
3. **Detection:** apply rules to each site's current KPI vector. Record severity, plain-language evidence and suggested investigation. No labels or training are used.
4. **Health score:** healthy = 100; warning = 80 minus 10 per additional alert (floor 50); critical = 45 minus 5 per additional alert (floor 0); missing sample = 0/offline. Network health is the arithmetic mean over the currently filtered sites. It is not an industry-standard availability metric.
5. **Dashboard:** Streamlit handles interaction and Plotly chart rendering. Historical data is limited to the selected reporting hour and selected cell, with missing readings shown as gaps. SQLite writes are transactional.
6. **Validation:** unittest covers normal, each injected class, combined faults, exact boundaries, invalid telemetry, reproducibility, left joins and database advancement. CLI evaluation compares all expected site-hours against known injection labels.

## Example workflow
CELL-003 reports PRB above 85% and throughput below 5 Mbps at the showcase hour. The engine labels it congestion and recommends a busy-hour capacity investigation. CELL-006 has an expected hour without an actual reading; it is marked Offline with a possible site/telemetry outage alert. The system cannot distinguish site power failure from collectors or backhaul without further evidence.

## Evaluation methodology
Binary fault detection: actual positive = any injected non-normal label; predicted positive = site status not Healthy. TP, FP, FN and TN are counted per expected site-hour. Precision = TP/(TP+FP); recall = TP/(TP+FN); F1 = 2PR/(P+R). Class recall measures whether the injected class occurs among that site's predicted alerts. Exact synthetic results are recorded in TEST_RESULTS.txt.

Synthetic cases deliberately follow the threshold definitions, producing an optimistic test. Independent measured operator data, labelled incidents and operator-specific threshold calibration would be necessary for real validation.

## Limitations and future work
- Synthetic KPIs lack spatial correlation, subscriber mobility, realistic RF propagation and prolonged incident patterns.
- Missing telemetry is not proof of a physical outage.
- Thresholds are demonstration assumptions and may vary by radio technology, vendor, traffic, bandwidth and operator.
- Single snapshot rules may be noisy; add persistence/hysteresis (e.g. three consecutive hours), rolling baseline and incident grouping.
- Add ingestion adapters for actual counters, secure role-based access, alert acknowledgements and cluster-level correlation for production.
- Expand to NR-specific metrics and separate LTE and NR definitions before claiming technology-specific validation.

## Conclusion
The system demonstrates telecom KPI interpretation, deterministic data generation, SQL persistence, explainable fault rules and a dashboard. It solves a simplified network-monitoring problem while remaining straightforward to explain in interviews.
