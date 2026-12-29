"""Reproducible hourly LTE-like KPI simulation. No real subscriber data."""
from datetime import datetime, timedelta
import math
import random

FAULTS = ("Poor coverage", "Interference", "Congestion", "Handover issue",
          "Radio link degradation", "Site / telemetry outage")
START = datetime(2026, 11, 30, 0, 0)
DEFAULT_HOURS = 30 * 24
DEFAULT_SITES = 50
DEFAULT_SEED = 42

def site_catalog(count=DEFAULT_SITES):
    return [(f"CELL-{i+1:03d}", ("North", "East", "South", "West", "Central")[i % 5])
            for i in range(count)]

def generate_hour(index, count=DEFAULT_SITES, seed=DEFAULT_SEED, showcase=False):
    """Yield (site_id, timestamp, injection, telemetry or None) for each cell."""
    when = START + timedelta(hours=index)
    stamp = when.isoformat(sep=" ", timespec="minutes")
    for i, (site, _) in enumerate(site_catalog(count)):
        rng = random.Random(seed * 1_000_003 + index * 1009 + i)
        # A shared daily traffic profile with per-site variation.
        busy = (1 + math.cos((when.hour - 19) * math.pi / 12)) / 2
        base = random.Random(seed + i * 31)
        r = rng.gauss(-88 + base.uniform(-6, 6), 3)
        q = rng.gauss(-9 - 2 * busy, 1)
        s = rng.gauss(19 - 5 * busy, 2)
        prb = rng.gauss(28 + 45 * busy + base.uniform(-5, 5), 5)
        speed = rng.gauss(65 - 32 * busy - max(0, prb-60) * 0.3, 4)
        cdr = rng.uniform(.1, .9) + .35 * busy
        ho = rng.uniform(97, 99.8)
        # Independent random injected events; final demo hour shows all six classes.
        fault = FAULTS[i] if showcase and i < len(FAULTS) else (
            rng.choice(FAULTS) if rng.random() < .045 else "Normal")
        if fault == "Poor coverage":
            r, q, s = rng.uniform(-125,-113), rng.uniform(-13,-10), rng.uniform(2,6)
        elif fault == "Interference":
            r, s, q = rng.uniform(-96,-80), rng.uniform(-8,-1), rng.uniform(-14,-11)
        elif fault == "Congestion":
            prb, speed = rng.uniform(88,100), rng.uniform(.5,4.5)
        elif fault == "Handover issue":
            ho = rng.uniform(72,94)
        elif fault == "Radio link degradation":
            q, cdr = rng.uniform(-22,-16), rng.uniform(2.5,8)
        if fault == "Site / telemetry outage":
            yield site, stamp, fault, None
            continue
        clip = lambda v, lo, hi: round(max(lo, min(hi, v)), 2)
        values = (clip(r,-140,-45),clip(q,-30,0),clip(s,-20,40),
                  clip(speed,0,150),clip(cdr,0,100),clip(ho,0,100),clip(prb,0,100))
        yield site, stamp, fault, values
