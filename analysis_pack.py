"""Build spreadsheet and Tableau inputs from a read-only SQLite warehouse."""
from collections import defaultdict
import csv
from pathlib import Path
import sqlite3
from statistics import median, mean

def evaluate(rows):
    last = max(r["month_key"] for r in rows)
    train = [r for r in rows if r["month_key"] < last and r["hours"] is not None]
    test = [r for r in rows if r["month_key"] == last and r["hours"] is not None]
    if not train or not test:
        return []
    baseline = median(r["hours"] for r in train)
    scores = []
    for keys in [(), ("priority_code",), ("queue_name",), ("priority_code","queue_name")]:
        def key(row):
            return tuple(row[k] for k in keys)
        groups = defaultdict(list)
        for r in train:
            groups[key(r)].append(r["hours"])
        model = {k: median(v) for k,v in groups.items()}
        mae = mean(abs(r["hours"] - model.get(key(r),baseline)) for r in test)
        scores.append(("+".join(keys) or "Baseline",last,len(train),len(test),round(mae,4)))
    return scores

def extract(path):
    conn = sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro", uri=True)
    try:
        conn.row_factory = sqlite3.Row
        if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or conn.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Warehouse checks failed")
        rows = [dict(r) for r in conn.execute("SELECT * FROM ticket_detail ORDER BY ticket_id")]
        if not rows or len(rows)!=conn.execute("SELECT COUNT(*) FROM ticket_fact").fetchone()[0]:
            raise ValueError("Check fact and dimension joins")
        return rows
    finally:
        conn.close()

def build(database="warehouse.sqlite",output="analysis"):
    from openpyxl import Workbook
    from openpyxl.chart import BarChart,Reference
    from openpyxl.styles import Font,PatternFill
    rows=extract(database)
    out=Path(output)
    out.mkdir(exist_ok=False)
    with (out/"tableau.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    book=Workbook()
    summary=book.active
    summary.title="Workload"
    summary.append(["Queue","Tickets","Resolved","Open","Reopened"])
    for i,q in enumerate(sorted(set(r["queue_name"] for r in rows)),2):
        group=[r for r in rows if r["queue_name"]==q]
        summary.append([q,len(group),sum(r["hours"] is not None for r in group),f"=B{i}-C{i}",sum(r["reopened"] for r in group)])
    chart=BarChart()
    chart.title="Tickets by queue"
    chart.add_data(Reference(summary,min_col=2,min_row=1,max_row=summary.max_row),titles_from_data=True)
    chart.set_categories(Reference(summary,min_col=1,min_row=2,max_row=summary.max_row))
    summary.add_chart(chart,"A9")
    scores=book.create_sheet("Holdout")
    scores.append(["Features","Month","Train","Test","MAE (hours)"])
    for score in evaluate(rows):
        scores.append(score)
    if scores.max_row==1:
        scores.append(["Insufficient resolved history"])
    detail=book.create_sheet("Tickets")
    detail.append(list(rows[0]))
    for row in rows:
        detail.append(list(row.values()))
    for sheet in book:
        sheet.freeze_panes="A2"
        sheet.auto_filter.ref=sheet.dimensions
        for c in sheet[1]:
            c.font=Font(bold=True,color="FFFFFF")
            c.fill=PatternFill("solid",fgColor="16314A")
            sheet.column_dimensions[c.column_letter].width=32 if c.column==1 else 19
    book.save(out/"operations.xlsx")

if __name__=="__main__":
    build()
