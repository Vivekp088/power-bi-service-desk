"""SQLite backup, integrity verification, query plan and restore drill."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3
from verify_database import verify

def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True)

def health(conn):
    if conn.execute("PRAGMA integrity_check").fetchall()!=[("ok",)]:
        raise ValueError("Integrity check failed")
    if conn.execute("PRAGMA foreign_key_check").fetchall():
        raise ValueError("Foreign key violation")
    return conn.execute("SELECT COUNT(*) FROM ticket_fact").fetchone()[0]

def copy_database(source,destination):
    target=Path(destination)
    with closing(readonly(source)) as src:
        count=health(src)
        with target.open("xb"):
            pass
        try:
            dst=sqlite3.connect(target)
            try:
                src.backup(dst)
                if health(dst)!=count:
                    raise ValueError("Backup count mismatch")
            finally:
                dst.close()
        except Exception:
            target.unlink()
            raise
    return count

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["health","backup","restore","explain"])
    p.add_argument("source")
    p.add_argument("destination",nargs="?")
    a=p.parse_args()
    if a.action in ("backup","restore"):
        if not a.destination:
            p.error("A new destination path is required")
        print(f"Copied and verified {copy_database(a.source,a.destination)} rows")
    else:
        with closing(readonly(a.source)) as db:
            if a.action=="health":
                print(f"Integrity OK; {health(db)} tickets")
                verify(db)
            else:
                print(*db.execute("EXPLAIN QUERY PLAN SELECT ticket_id FROM ticket_fact WHERE queue_id=? AND month_key=?",(3,"2026-01")),sep="\n")

if __name__=="__main__":
    main()
