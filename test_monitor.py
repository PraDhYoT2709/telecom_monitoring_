import unittest
import tempfile
from pathlib import Path
from ran_monitor.rules import assess, site_status
from ran_monitor.simulator import generate_hour, FAULTS
from ran_monitor import store
from ran_monitor.analysis import analyze

HEALTHY = dict(received=True,rsrp=-90,rsrq=-10,sinr=15,throughput=30,cdr=.5,hosr=99,prb=50)

class RuleTests(unittest.TestCase):
    def test_healthy(self):
        self.assertEqual(site_status(assess(HEALTHY)), ("Healthy",100))

    def test_fault_rules(self):
        variants = [
            ({"rsrp":-115},"Poor coverage"),
            ({"rsrp":-85,"sinr":-5},"Interference"),
            ({"prb":95,"throughput":3},"Congestion"),
            ({"hosr":90},"Handover issue"),
            ({"cdr":4,"rsrq":-17},"Radio link degradation"),
            ({"received":False},"Site / telemetry outage")]
        for changed,expected in variants:
            with self.subTest(expected=expected):
                self.assertIn(expected,[x.fault for x in assess({**HEALTHY,**changed})])

    def test_isolated_metric(self):
        self.assertEqual(assess({**HEALTHY,"prb":90})[0].fault,"KPI threshold breach")

    def test_threshold_equality(self):
        self.assertFalse(assess({**HEALTHY,"prb":85,"cdr":2,"rsrp":-110,"rsrq":-15,
                                 "sinr":0,"hosr":95,"throughput":5}))

    def test_invalid_sample(self):
        self.assertEqual(assess({**HEALTHY,"rsrp":float("nan")})[0].fault,"Incomplete telemetry")

    def test_multi_fault(self):
        alerts = assess({**HEALTHY,"prb":95,"throughput":1,"hosr":80})
        self.assertEqual({a.fault for a in alerts},{"Congestion","Handover issue"})
        self.assertEqual(site_status(alerts),("Critical",40))

    def test_offline_precedence(self):
        self.assertEqual(site_status(assess({"received":False})),("Offline",0))

class SimulationTests(unittest.TestCase):
    def test_reproducible(self):
        self.assertEqual(list(generate_hour(2)),list(generate_hour(2)))

    def test_showcase(self):
        for index,(_,_,fault,values) in enumerate(generate_hour(0,6,showcase=True)):
            self.assertEqual(fault,FAULTS[index])
            row = {"received":values is not None}
            if values is not None:
                row.update(zip(["rsrp","rsrq","sinr","throughput","cdr","hosr","prb"], values))
            self.assertIn(fault,[a.fault for a in assess(row)])

class DatabaseTests(unittest.TestCase):
    def test_seed_query_and_advance(self):
        with tempfile.TemporaryDirectory() as tmp:
            db=Path(tmp)/"test.db"
            store.initialize(db,hours=3,count=6)
            store.initialize(db,hours=3,count=6)
            times=store.stamps(db)
            self.assertEqual(len(times),3)
            df=store.snapshot(times[0],db)
            self.assertEqual(len(df),6)
            sites,alerts=analyze(df)
            self.assertEqual(set(alerts.fault),set(FAULTS))
            self.assertEqual((sites.status=="Offline").sum(),1)
            self.assertTrue(df.loc[df.received==0,"rsrp"].isna().all())
            self.assertEqual(len(store.ground_truth(db)),18)
            store.advance(db)
            self.assertEqual(len(store.stamps(db)),4)
            self.assertEqual(len(store.history("CELL-001",store.stamps(db)[0],2,db)),2)

if __name__=="__main__":
    unittest.main()
