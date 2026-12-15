"""Validated ETL for the original synthetic service-desk benchmark."""
import argparse
import csv
import io
import json
import hashlib
import os
from pathlib import Path
import re
import sqlite3

ROOT = Path(__file__).resolve().parent
QUEUES = {"Applications": 1, "Connectivity": 2, "Devices": 3, "Identity": 4}
PRIORITIES = {"P1": 4, "P2": 12, "P3": 24}
FIELDS = ["TicketID","OpenedMonth","Queue","Priority","Status","Hours","TargetHours","Reopened"]

def integer(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]+",value):
        raise ValueError("Expected nonnegative integer")
    return int(value)

def read_rows(path):
    rows, seen = [], set()
    with Path(path).open(newline="",encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != FIELDS:
            raise ValueError("Unexpected CSV header")
        for line,r in enumerate(reader,2):
            try:
                if None in r or any(v is None for v in r.values()):
                    raise ValueError("Unexpected row width")
                i=integer(r["TicketID"])
                if not 1<=i<=2147483647 or i in seen:
                    raise ValueError("Invalid or duplicate ticket ID")
                month=r["OpenedMonth"]
                if not re.fullmatch(r"[1-9][0-9]{3}-(0[1-9]|1[0-2])",month):
                    raise ValueError("Invalid month")
                q,p=QUEUES[r["Queue"]],r["Priority"]
                if integer(r["TargetHours"])!=PRIORITIES[p]:
                    raise ValueError("Inconsistent target")
                status=r["Status"]
                h=integer(r["Hours"]) if r["Hours"]!="" else None
                reopen=integer(r["Reopened"])
                if reopen not in (0,1) or (h is not None and h>2147483647) or not (
                    (status=="Open" and h is None and reopen==0) or (status=="Resolved" and h is not None)):
                    raise ValueError("Inconsistent ticket status")
                seen.add(i)
                rows.append((i,month,q,p,status,h,reopen))
            except (ValueError,KeyError) as exc:
                raise ValueError(f"Invalid CSV line {line}: {exc}") from exc
    if not rows:
        raise ValueError("Dataset empty")
    return rows

def export_csv(rows):
    """Canonical eight-column export of ticket_detail rows in selected order."""
    out=io.StringIO(newline="")
    writer=csv.writer(out,lineterminator="\r\n")
    writer.writerow(FIELDS)
    for row in rows:
        i,month,queue,priority,status,hours,target,reopened=row
        writer.writerow([int(i),month,queue,priority,status,"" if hours is None else int(hours),int(target),int(reopened)])
    return out.getvalue()

def dataset_identity(rows):
    """Digest normalized data, independent of CSV formatting and row order."""
    return hashlib.sha256(json.dumps(sorted(rows),separators=(",",":"),ensure_ascii=True).encode("ascii")).hexdigest()

def populate(conn, rows, dialect="sqlite"):
    if dialect not in {"sqlite","postgres","oracle"}:
        raise ValueError("Unsupported database")
    cursor=conn.cursor()
    mark={"sqlite":lambda i:"?","postgres":lambda i:"%s","oracle":lambda i:f":{i}"}[dialect]
    def insert(table,columns,values):
        placeholders=",".join(mark(i) for i in range(1,len(columns.split(","))+1))
        cursor.executemany(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})",values)
    try:
        insert("queue_dim","queue_id,queue_name",[(v,k) for k,v in QUEUES.items()])
        insert("priority_dim","priority_code,target_hours",list(PRIORITIES.items()))
        insert("month_dim","month_key",[(m,) for m in sorted({r[1] for r in rows})])
        insert("ticket_fact","ticket_id,month_key,queue_id,priority_code,status,hours,reopened",rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

def build_sqlite(source,destination):
    rows=read_rows(source)
    dest=Path(destination)
    # Reserve a new file exclusively; never replace an existing database.
    with dest.open("xb"):
        pass
    try:
        conn=sqlite3.connect(dest)
        try:
            conn.execute("PRAGMA foreign_keys=ON")
            conn.executescript((ROOT/"sql/schema.sql").read_text())
            populate(conn,rows)
            identity=dataset_identity(rows)
            source_label="matches synthetic benchmark" if identity==dataset_identity(read_rows(ROOT/"tickets.csv")) else "unverified import"
            with conn:
                conn.execute("CREATE TABLE dataset_metadata (source_label TEXT NOT NULL, normalized_sha256 TEXT NOT NULL)")
                conn.execute("INSERT INTO dataset_metadata VALUES (?,?)",(source_label,identity))
            assert conn.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
            assert not conn.execute("PRAGMA foreign_key_check").fetchall()
        finally:
            conn.close()
    except Exception:
        dest.unlink()
        raise
    return len(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",default=str(ROOT/"tickets.csv"))
    p.add_argument("--engine",choices=["sqlite","postgres","oracle"],default="sqlite")
    p.add_argument("--output",default="warehouse.sqlite")
    args=p.parse_args()
    if args.engine=="sqlite":
        n=build_sqlite(args.source,args.output)
    else:
        rows=read_rows(args.source)
        if args.engine=="postgres":
            import psycopg
            conn=psycopg.connect(os.environ["DATABASE_URL"])
        else:
            import oracledb
            conn=oracledb.connect(user=os.environ["ORACLE_USER"],password=os.environ["ORACLE_PASSWORD"],dsn=os.environ["ORACLE_DSN"])
        try:
            populate(conn,rows,args.engine)
            n=len(rows)
        finally:
            conn.close()
    print(f"Loaded {n} tickets; source SHA-256: {hashlib.sha256(Path(args.source).read_bytes()).hexdigest()}")

if __name__=="__main__":
    main()
