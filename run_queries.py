"""Execute the six checked-in analytical queries, not arbitrary user SQL."""
import argparse
from contextlib import closing
import os
import sqlite3
from pathlib import Path
from warehouse import ROOT

def analysis_statements():
    # Checked-in file contains only whole-line comments and simple SQL statements.
    text=(ROOT/"sql/analysis.sql").read_text(encoding="utf-8")
    return [s.strip() for s in "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("--")).split(";") if s.strip()]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine",choices=["sqlite","postgres"],default="sqlite")
    p.add_argument("--database",default="warehouse.sqlite")
    a=p.parse_args()
    if a.engine=="postgres":
        import psycopg
        conn=psycopg.connect(os.environ["DATABASE_URL"])
    else:
        conn=sqlite3.connect(Path(a.database).resolve().as_uri()+"?mode=ro",uri=True)
    with closing(conn):
        for i,s in enumerate(analysis_statements(),1):
            rows=conn.execute(s).fetchall()
            print(f"Query {i}: {len(rows)} rows")
        assert i==6
if __name__=="__main__":main()
