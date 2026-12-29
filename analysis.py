"""Apply rules to telemetry and construct dashboard-friendly records."""
import pandas as pd
from .rules import assess, site_status

def analyze(frame):
    site_rows, alert_rows = [], []
    for row in frame.to_dict("records"):
        alerts = assess(row)
        status, score = site_status(alerts)
        site_rows.append({**row, "status":status, "health_score":score,
                          "suspected_faults": "; ".join(a.fault for a in alerts) or "None"})
        for a in alerts:
            alert_rows.append({"site_id":row["site_id"], "ts":row["ts"], "region":row["region"],
                               "fault":a.fault, "severity":a.severity, "evidence":a.evidence,
                               "recommended_action":a.action})
    return (pd.DataFrame(site_rows, columns=[*frame.columns,"status","health_score","suspected_faults"]),
            pd.DataFrame(alert_rows, columns=["site_id","ts","region","fault","severity","evidence","recommended_action"]))
