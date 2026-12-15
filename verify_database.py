"""Reconcile all database engines against the immutable benchmark CSV."""
import argparse
import csv
import os
import sqlite3
from warehouse import ROOT

def verify(conn):
    cur=conn.cursor()
    try:
        cur.execute("SELECT queue_name,tickets,resolved,open_count,within_target,compliance_pct,reopened_pct FROM queue_kpi")
        actual={r[0]:tuple(round(float(x),1) for x in r[1:]) for r in cur.fetchall()}
        cur.execute("SELECT COUNT(*),COUNT(hours),COUNT(*)-COUNT(hours),SUM(within_target),ROUND(100.0*SUM(within_target)/NULLIF(COUNT(hours),0),1),ROUND(100.0*SUM(reopened)/NULLIF(COUNT(hours),0),1) FROM ticket_detail")
        actual["All"]=tuple(round(float(x),1) for x in cur.fetchone())
        with (ROOT/"benchmark.csv").open(newline="") as f:
            expected={r[0]:tuple(float(x) for x in r[1:]) for r in list(csv.reader(f))[1:]}
        if actual!=expected:
            raise AssertionError(f"Benchmark mismatch: {actual!r}")
        print("PASS: all five KPI rows match the benchmark")
        return actual
    finally:
        cur.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--engine",choices=["sqlite","postgres","oracle"],default="sqlite")
    p.add_argument("--database",default="warehouse.sqlite")
    a=p.parse_args()
    if a.engine=="sqlite":
        from pathlib import Path
        conn=sqlite3.connect(Path(a.database).resolve().as_uri()+"?mode=ro",uri=True)
    elif a.engine=="postgres":
        import psycopg
        conn=psycopg.connect(os.environ["DATABASE_URL"])
    else:
        import oracledb
        conn=oracledb.connect(user=os.environ["ORACLE_USER"],password=os.environ["ORACLE_PASSWORD"],dsn=os.environ["ORACLE_DSN"])
    try:
        verify(conn)
    finally:
        conn.close()

if __name__=="__main__":
    main()
