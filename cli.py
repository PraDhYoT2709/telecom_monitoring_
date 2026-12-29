"""Generate data, advance simulation, export a snapshot or evaluate on synthetic labels."""
import argparse
from pathlib import Path
import pandas as pd
from ran_monitor import store
from ran_monitor.analysis import analyze

def evaluate(path):
    with store.connect(path) as conn:
        actual = pd.read_sql_query(store.BASE, conn)
    sites, alerts = analyze(actual)
    truth = store.ground_truth(path)
    merged = sites.merge(truth,on=["site_id","ts"],validate="one_to_one")
    y = merged.injected_fault.ne("Normal")
    predicted = merged.status.ne("Healthy")
    tp,fp,fn,tn = [int(x.sum()) for x in [y & predicted, ~y & predicted, y & ~predicted, ~y & ~predicted]]
    precision = tp/(tp+fp) if tp+fp else 0
    recall = tp/(tp+fn) if tp+fn else 0
    f1 = 2*precision*recall/(precision+recall) if precision+recall else 0
    print(f"Synthetic binary detection only: {len(merged):,} expected site-hours")
    print(f"TP={tp} FP={fp} FN={fn} TN={tn}")
    print(f"Precision={precision:.3f} Recall={recall:.3f} F1={f1:.3f}")
    print("Class-specific recall (matching injected fault among all predicted alerts):")
    pairs = alerts[["site_id","ts","fault"]].drop_duplicates().rename(columns={"fault":"injected_fault"})
    matched = truth.merge(pairs.assign(matched=True),how="left",on=["site_id","ts","injected_fault"])
    for fault,group in matched[matched.injected_fault!="Normal"].groupby("injected_fault"):
        hits = int(group.matched.eq(True).sum())
        print(f"  {fault}: {hits}/{len(group)} ({hits/len(group):.1%})")
    print("These results are not real-world validation: injected faults intentionally follow demo rules.")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db",type=Path,default=store.DEFAULT_DB)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("init")
    sub.add_parser("advance")
    e = sub.add_parser("export")
    e.add_argument("--out",type=Path,default=Path("exports"))
    sub.add_parser("evaluate")
    a = p.parse_args()
    store.initialize(a.db)
    if a.command == "init":
        print(f"Ready: {a.db}; {len(store.stamps(a.db))} reporting hours")
    elif a.command == "advance":
        store.advance(a.db)
        print("Latest hour:",store.stamps(a.db)[0])
    elif a.command == "export":
        sites,alerts = analyze(store.snapshot(store.stamps(a.db)[0],a.db))
        a.out.mkdir(parents=True,exist_ok=True)
        sites.to_csv(a.out/"site_snapshot.csv",index=False)
        alerts.to_csv(a.out/"network_alerts.csv",index=False)
        print(f"Exported {len(sites)} site rows and {len(alerts)} alerts to {a.out}")
    else:
        evaluate(a.db)
if __name__=="__main__":
    main()
