"""SQLite persistence: expected reporting slots are separate from received samples."""
from pathlib import Path
import sqlite3
from contextlib import contextmanager
import pandas as pd
from .simulator import site_catalog, generate_hour, DEFAULT_HOURS, DEFAULT_SITES

DEFAULT_DB = Path(__file__).resolve().parents[1] / "data" / "network.db"

@contextmanager
def connect(path=DEFAULT_DB):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=20)
    try:
        conn.execute("PRAGMA foreign_keys=ON")
        with conn:
            yield conn
    finally:
        conn.close()

def initialize(path=DEFAULT_DB, hours=DEFAULT_HOURS, count=DEFAULT_SITES):
    """Create and seed a database on first use; never overwrite an existing history."""
    with connect(path) as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS sites(site_id TEXT PRIMARY KEY, region TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS expected(
            site_id TEXT REFERENCES sites(site_id), ts TEXT NOT NULL,
            PRIMARY KEY(site_id, ts));
        CREATE TABLE IF NOT EXISTS telemetry(
            site_id TEXT, ts TEXT, rsrp REAL, rsrq REAL, sinr REAL, throughput REAL,
            cdr REAL, hosr REAL, prb REAL, PRIMARY KEY(site_id,ts),
            FOREIGN KEY(site_id,ts) REFERENCES expected(site_id,ts));
        CREATE TABLE IF NOT EXISTS simulation_truth(
            site_id TEXT, ts TEXT, injected_fault TEXT NOT NULL,
            PRIMARY KEY(site_id,ts), FOREIGN KEY(site_id,ts) REFERENCES expected(site_id,ts));
        CREATE INDEX IF NOT EXISTS idx_expected_ts ON expected(ts);
        """)
        conn.execute("BEGIN IMMEDIATE")
        if conn.execute("SELECT COUNT(*) FROM expected").fetchone()[0]:
            return
        conn.executemany("INSERT OR IGNORE INTO sites VALUES (?,?)", site_catalog(count))
        for index in range(hours):
            _insert(conn, index, count, showcase=index == hours - 1)

def _insert(conn, index, count, showcase=False):
    rows = list(generate_hour(index, count, showcase=showcase))
    conn.executemany("INSERT INTO expected VALUES (?,?)", [(s,ts) for s,ts,_,_ in rows])
    conn.executemany("INSERT INTO simulation_truth VALUES (?,?,?)", [(s,ts,f) for s,ts,f,_ in rows])
    conn.executemany("INSERT INTO telemetry VALUES (?,?,?,?,?,?,?,?,?)",
                     [(s,ts,*v) for s,ts,_,v in rows if v is not None])

def advance(path=DEFAULT_DB):
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        index = conn.execute("SELECT COUNT(DISTINCT ts) FROM expected").fetchone()[0]
        count = conn.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
        if not count:
            raise RuntimeError("Initialize the database first.")
        _insert(conn, index, count)
    return index

def stamps(path=DEFAULT_DB):
    with connect(path) as conn:
        return [x[0] for x in conn.execute("SELECT DISTINCT ts FROM expected ORDER BY ts DESC")]

BASE = """
SELECT e.site_id, e.ts, s.region, CASE WHEN t.site_id IS NULL THEN 0 ELSE 1 END AS received,
       t.rsrp,t.rsrq,t.sinr,t.throughput,t.cdr,t.hosr,t.prb
FROM expected e JOIN sites s ON e.site_id=s.site_id
LEFT JOIN telemetry t ON e.site_id=t.site_id AND e.ts=t.ts
"""
def snapshot(ts, path=DEFAULT_DB):
    with connect(path) as conn:
        return pd.read_sql_query(BASE+" WHERE e.ts=? ORDER BY e.site_id", conn, params=(ts,))

def history(site, end, hours=72, path=DEFAULT_DB):
    with connect(path) as conn:
        df = pd.read_sql_query(BASE+" WHERE e.site_id=? AND e.ts<=? ORDER BY e.ts DESC LIMIT ?",
                               conn, params=(site,end,hours))
    return df.sort_values("ts").reset_index(drop=True)

def ground_truth(path=DEFAULT_DB):
    with connect(path) as conn:
        return pd.read_sql_query("SELECT * FROM simulation_truth", conn)
