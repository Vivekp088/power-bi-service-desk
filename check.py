"""Independent SQLite cross-check for the generated sample."""
import sqlite3, csv, base64, json, re
from build import BASE, MODEL, REPORT

raw = (BASE / "tickets.csv").read_bytes()
model = json.loads((BASE / MODEL / 'model.bim').read_text())
table = model["model"]["tables"][0]
expression = table['partitions'][0]['source']['expression'][1]
assert base64.b64decode(re.search(r'FromText\("([^"]+)"', expression)[1]) == raw
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE tickets(TicketID INTEGER PRIMARY KEY, OpenedMonth, Queue, Priority, Status, Hours INTEGER, TargetHours INTEGER, Reopened INTEGER)")
rows = list(csv.reader(raw.decode().splitlines()))
assert rows[0] == [c['name'] for c in table['columns']]
db.executemany("INSERT INTO tickets VALUES (?,?,?,?,?,?,?,?)",[[v or None for v in r] for r in rows[1:]])
assert db.execute("SELECT count(*) FROM tickets WHERE (Status='Open') != (Hours IS NULL) OR (Status='Open' AND Reopened=1)").fetchone()[0] == 0
sql = (BASE / 'audit.sql').read_text()
summary = db.execute(sql.replace("GROUP BY Queue","").replace("COALESCE(Queue, 'All')","'All'"))
print(*(x[0] for x in summary.description),sep=',')
total = summary.fetchone()
assert total[1]==600 and total[2]+total[3]==total[1]
teams=db.execute(sql).fetchall()
assert all(sum(t[i] for t in teams)==total[i] for i in range(1,5))
for row in [total,*teams]:
    print(*row,sep=',')
files=list((BASE/REPORT).rglob('visual.json'))
assert len(files)==8
for f in files:
    for selection in json.loads(f.read_text())['visual']['query']['queryState'].values():
        kind,field=next(iter(selection['projections'][0]['field'].items()))
        assert field['Property'] in [c['name'] for c in table[kind.lower()+'s']]
