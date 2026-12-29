"""Explainable, configurable KPI rules. These are demo thresholds, not standards."""
from dataclasses import dataclass
from math import isfinite

@dataclass(frozen=True)
class Thresholds:
    rsrp: float = -110
    rsrq: float = -15
    sinr: float = 0
    throughput: float = 5
    cdr: float = 2
    hosr: float = 95
    prb: float = 85
    strong_rsrp: float = -100

LIMITS = Thresholds()
KPIS = {
    "rsrp": ("RSRP", "dBm"),
    "rsrq": ("RSRQ", "dB"),
    "sinr": ("SINR", "dB"),
    "throughput": ("Throughput", "Mbps"),
    "cdr": ("Call drop rate", "%"),
    "hosr": ("Handover success", "%"),
    "prb": ("PRB utilization", "%"),
}

@dataclass(frozen=True)
class Alert:
    fault: str
    severity: str
    evidence: str
    action: str

def assess(row, t=LIMITS):
    """Return all matching suspected faults; never use simulation labels."""
    alerts = []
    def add(fault, severity, evidence, action):
        alerts.append(Alert(fault, severity, evidence, action))
    if not row.get("received", True):
        return [Alert("Site / telemetry outage", "Critical",
                      "No sample for this expected reporting hour",
                      "Check collection pipeline, backhaul and site power.")]
    try:
        values = {k: float(row[k]) for k in KPIS}
        if not all(isfinite(v) for v in values.values()):
            raise ValueError("Invalid values")
    except (KeyError, ValueError, TypeError):
        return [Alert("Incomplete telemetry", "Warning", "One or more KPIs missing or invalid",
                      "Validate the collector and KPI payload.")]
    r, q, s, speed, drop, ho, prb = [values[k] for k in KPIS]
    if r < t.rsrp:
        add("Poor coverage", "Critical" if r < -120 else "Warning",
            f"RSRP {r:.1f} dBm < {t.rsrp} dBm", "Inspect antenna tilt, coverage and RF path.")
    if r >= t.strong_rsrp and s < t.sinr:
        add("Interference", "Warning", f"RSRP {r:.1f} dBm; SINR {s:.1f} dB",
            "Investigate interference, overlapping coverage and neighbour planning.")
    if prb > t.prb and speed < t.throughput:
        add("Congestion", "Critical" if speed < 2 else "Warning",
            f"PRB {prb:.1f}%; throughput {speed:.1f} Mbps",
            "Review busy-hour traffic, scheduling and capacity.")
    if ho < t.hosr:
        add("Handover issue", "Critical" if ho < 85 else "Warning",
            f"HOSR {ho:.1f}% < {t.hosr}%", "Review neighbour relations and handover configuration.")
    if drop > t.cdr and q < t.rsrq:
        add("Radio link degradation", "Critical" if drop > 5 else "Warning",
            f"CDR {drop:.2f}%; RSRQ {q:.1f} dB",
            "Investigate radio quality, interference and coverage.")
    # Flag isolated abnormal KPIs that do not establish a probable fault class.
    bad = []
    for k, limit, high_bad in [("rsrp",t.rsrp,False),("rsrq",t.rsrq,False),
        ("sinr",t.sinr,False),("throughput",t.throughput,False),("cdr",t.cdr,True),
        ("hosr",t.hosr,False),("prb",t.prb,True)]:
        if (values[k] > limit if high_bad else values[k] < limit):
            bad.append(f"{KPIS[k][0]} {values[k]:.1f} {KPIS[k][1]}")
    if bad and not alerts:
        add("KPI threshold breach", "Warning", "; ".join(bad),
            "Inspect related KPIs and historical trends before assigning a cause.")
    return alerts

def site_status(alerts):
    if any(a.fault == "Site / telemetry outage" for a in alerts):
        return "Offline", 0
    if any(a.severity == "Critical" for a in alerts):
        return "Critical", max(0, 45 - 5 * (len(alerts)-1))
    if alerts:
        return "Warning", max(50, 80 - 10 * (len(alerts)-1))
    return "Healthy", 100
