"""Prepare a separate incident-level CSV from the UCI event log (CC BY 4.0).
Preserve source SLA flag; never substitute synthetic priority targets.
"""
import argparse,csv
from datetime import datetime
from pathlib import Path
FIELDS=["IncidentID","OpenedMonth","Priority","FinalState","SourceSLAFlag","ElapsedHours","ReassignmentCount","ReopenCount","EventRows"]
REQUIRED={"number","incident_state","opened_at","sys_updated_at","resolved_at","priority","made_sla","reassignment_count","reopen_count"}
def date(value):
    for fmt in ("%d/%m/%Y %H:%M","%d/%m/%Y %H:%M:%S"):
        try:return datetime.strptime(value,fmt)
        except (ValueError,TypeError):pass
    return None
def clean(value):
    return value.strip() if value and value.strip()!="?" else ""
def safe(value):
    # Text is retained only for bounded anonymized categories; neutralize CSV formulas.
    s=clean(value)[:120]
    return "'"+s if s.startswith(("=","+","-","@","\t","\r")) else s
def count(value):
    s=clean(value)
    return int(s) if s.isascii() and s.isdigit() and len(s)<=9 else ""
def prepare(source,output):
    groups={};total=0
    with Path(source).open(encoding="utf-8-sig",newline="") as f:
        reader=csv.DictReader(f)
        if not REQUIRED.issubset(reader.fieldnames or []):raise ValueError("Missing UCI fields")
        for r in reader:
            total+=1
            if total>250000:raise ValueError("Input row limit exceeded")
            key=clean(r["number"]);updated=date(r["sys_updated_at"])
            if not key or updated is None:continue
            old=groups.get(key)
            if old is None:groups[key]=(updated,r,1)
            elif updated>=old[0]:groups[key]=(updated,r,old[2]+1)
            else:groups[key]=(old[0],old[1],old[2]+1)
    if not groups:raise ValueError("No usable incident rows")
    with Path(output).open("x",encoding="utf-8",newline="") as f:
        writer=csv.writer(f);writer.writerow(FIELDS)
        for i,(_,(_,r,n)) in enumerate(sorted(groups.items()),1):
            opened,resolved=date(r["opened_at"]),date(r["resolved_at"])
            elapsed=round((resolved-opened).total_seconds()/3600,4) if opened and resolved and resolved>=opened else ""
            flag=clean(r["made_sla"]).lower();flag=flag if flag in ("true","false") else ""
            writer.writerow([i,opened.strftime("%Y-%m") if opened else "",safe(r["priority"]),safe(r["incident_state"]),flag,elapsed,count(r["reassignment_count"]),count(r["reopen_count"]),n])
    return {"input_event_rows":total,"incidents":len(groups),"usable_event_rows":sum(x[2] for x in groups.values()),"source":"UCI 498; latest valid update per incident; ties use last input row; elapsed wall-clock hours (not business-hours SLA)"}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source");p.add_argument("--output",required=True);a=p.parse_args();print(prepare(a.source,a.output))
if __name__=="__main__":main()
