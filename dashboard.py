"""Streamlit read-only dashboard over the SQLite warehouse."""
from pathlib import Path
import sqlite3
from contextlib import closing
import pandas as pd
import streamlit as st
from warehouse import export_csv

st.set_page_config(page_title="Service Desk Intelligence",layout="wide")
st.title("Service Desk Intelligence")
st.caption("Vivek Patel · ITSM / Business intelligence")
db=Path(__file__).resolve().with_name("warehouse.sqlite")
if not db.exists():
    st.error("Build the warehouse first: python warehouse.py")
    st.stop()

def query(sql,params=()):
    with closing(sqlite3.connect(db.as_uri()+"?mode=ro",uri=True)) as conn:
        return pd.read_sql_query(sql,conn,params=params)
try:
    metadata=query("SELECT source_label,normalized_sha256 FROM dataset_metadata")
    st.caption("Dataset: "+str(metadata.iloc[0]["source_label"])+" | normalized digest "+str(metadata.iloc[0]["normalized_sha256"]))
except (sqlite3.Error,pd.errors.DatabaseError,IndexError,KeyError):
    st.caption("Dataset: provenance unavailable (older warehouse); rebuild separately to record identity.")
q=st.sidebar.multiselect("Queue",["Applications","Connectivity","Devices","Identity"],default=["Applications","Connectivity","Devices","Identity"])
p=st.sidebar.multiselect("Priority",["P1","P2","P3"],default=["P1","P2","P3"])
months=query("SELECT month_key FROM month_dim ORDER BY month_key")["month_key"].tolist()
m=st.sidebar.multiselect("Opened month",months,default=months)
if not q or not p or not m:
    st.info("Select at least one value in each filter.")
    st.stop()
def markers(x): return ",".join("?" for _ in x)
where=f" WHERE queue_name IN ({markers(q)}) AND priority_code IN ({markers(p)}) AND month_key IN ({markers(m)})"
params=tuple(q+p+m)
data=query("SELECT * FROM ticket_detail"+where,params)
resolved=data["hours"].notna().sum()
within=data["within_target"].sum()
cols=st.columns(4)
for c,label,value in zip(cols,["Tickets","Resolved","Open workload","SLA compliance"],[len(data),int(resolved),len(data)-int(resolved),f"{100*within/resolved:.1f}%" if resolved else "N/A"]):
    c.metric(label,value)
st.caption("SLA = resolved within target / resolved. Open tickets are separate; this dataset has no ticket age or assignment timestamps.")
queue=query("SELECT queue_name,COUNT(*) AS tickets,COUNT(hours) AS resolved,COUNT(*)-COUNT(hours) AS backlog,COUNT(hours)-SUM(within_target) AS misses,ROUND(100.0*SUM(within_target)/NULLIF(COUNT(hours),0),1) AS compliance_pct FROM ticket_detail"+where+" GROUP BY queue_name ORDER BY misses DESC",params)
left,right=st.columns(2)
with left:
    st.subheader("SLA by queue (%)")
    st.bar_chart(queue.set_index("queue_name")["compliance_pct"])
with right:
    st.subheader("Resolved SLA misses")
    st.bar_chart(queue.set_index("queue_name")["misses"])
st.subheader("Monthly opened volume and unresolved workload")
trend=query("SELECT month_key,COUNT(*) AS opened,COUNT(*)-COUNT(hours) AS open_at_cutoff FROM ticket_detail"+where+" GROUP BY month_key ORDER BY month_key",params)
st.line_chart(trend.set_index("month_key"))
st.caption("Open at cutoff by opening cohort, not historical backlog.")
st.subheader("Queue summary")
st.dataframe(queue,hide_index=True)
st.subheader("Resolution duration")
if resolved:
    st.bar_chart(data.dropna(subset=["hours"]).groupby("hours").size().rename("resolved tickets"))
else:
    st.info("No resolved tickets in this selection.")
st.subheader("Ticket detail")
st.dataframe(data,hide_index=True)
st.download_button("Download filtered CSV",export_csv([(r.ticket_id,r.month_key,r.queue_name,r.priority_code,r.status,None if pd.isna(r.hours) else r.hours,r.target_hours,r.reopened) for r in data.itertuples(index=False)]).encode("utf-8"),"filtered-tickets.csv","text/csv")
